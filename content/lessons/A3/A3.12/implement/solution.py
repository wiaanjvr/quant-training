import json

import polars as pl


def fee_schedule(manifest_path):
    """The manifest's fee schedule as a DataFrame: segment, account_type, bps."""
    with open(manifest_path, encoding="utf-8") as handle:
        schedule = json.load(handle)["fee_schedule_bps"]
    rows = [
        {"segment": segment, "account_type": account_type, "bps": bps}
        for segment, by_type in schedule.items()
        for account_type, bps in by_type.items()
    ]
    return pl.DataFrame(rows).sort("segment", "account_type")


def fee_rows(transactions):
    """The FEE rows with the cash held just before each one (lazy)."""
    return (
        transactions.sort("transaction_id")
        .with_columns((pl.col("amount").cum_sum().over("account_id") - pl.col("amount")).alias("cash_before"))
        .filter(pl.col("type") == "FEE")
        .select("account_id", pl.col("date").alias("fee_date"), "cash_before", (-pl.col("amount")).alias("charged"))
    )


def holdings_value(transactions, fees, prices):
    """Market value of each account's shares at the close on each of its fee dates (lazy)."""
    trades = transactions.filter(pl.col("type").is_in(["BUY", "SELL"])).with_columns(
        pl.when(pl.col("type") == "BUY").then(pl.col("quantity")).otherwise(-pl.col("quantity")).alias("signed")
    )
    return (
        trades.join(fees.select("account_id", "fee_date"), on="account_id")
        .filter(pl.col("date") <= pl.col("fee_date"))
        .group_by("account_id", "fee_date", "ticker")
        .agg(pl.col("signed").sum().alias("quantity"))
        .join(prices.select("date", "ticker", "close"), left_on=["fee_date", "ticker"], right_on=["date", "ticker"])
        .group_by("account_id", "fee_date")
        .agg((pl.col("quantity") * pl.col("close")).sum().alias("holdings"))
    )


def fee_run(transactions, prices, accounts, clients, schedule):
    """Every quarterly fee recomputed from the ledger, beside the fee actually charged."""
    fees = fee_rows(transactions)
    quarter_start = pl.col("fee_date").dt.truncate("1q")
    quarter_days = (quarter_start.dt.offset_by("1q") - quarter_start).dt.total_days()
    active = (pl.col("fee_date") - pl.max_horizontal("opened", quarter_start)).dt.total_days() + 1
    return (
        fees.join(holdings_value(transactions, fees, prices), on=["account_id", "fee_date"], how="left")
        .with_columns(pl.col("holdings").fill_null(0.0))
        .with_columns((pl.col("cash_before") + pl.col("holdings")).alias("value"))
        .join(accounts.lazy().select("account_id", "client_id", "account_type", "opened"), on="account_id")
        .join(clients.lazy().select("client_id", "segment"), on="client_id")
        .join(schedule.lazy(), on=["segment", "account_type"])
        .with_columns(quarter_days.alias("quarter_days"), pl.min_horizontal(active, quarter_days).alias("active_days"))
        .with_columns(
            (pl.col("value") * pl.col("bps") / 10_000 / 4 * pl.col("active_days") / pl.col("quarter_days"))
            .round(2)
            .alias("expected_fee"),
            pl.col("charged").alias("charged_fee"),
        )
        .select("account_id", "fee_date", "value", "bps", "active_days", "quarter_days", "expected_fee", "charged_fee")
        .sort("account_id", "fee_date")
        .collect()
    )


# Scratch area: the run, and the reconciliation.
transactions = pl.scan_parquet("transactions.parquet")
prices = pl.scan_parquet("prices.parquet")
accounts = pl.read_csv("accounts.csv", try_parse_dates=True)
clients = pl.read_csv("clients.csv", try_parse_dates=True)
schedule = fee_schedule("manifest.json")

run = fee_run(transactions, prices, accounts, clients, schedule)
breaks = run.filter(pl.col("expected_fee") != pl.col("charged_fee"))
print(run.head())
print(f"{run.height} fees recomputed, {breaks.height} differ from what was charged")
