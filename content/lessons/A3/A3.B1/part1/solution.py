# The data desk audit, part 1: find every discrepancy and name its cause.

import numpy as np
import pandas as pd

HALF_CENT = 0.005
POWERS_OF_TEN = [10.0, 100.0, 1000.0, 0.1, 0.01, 0.001]


def first_cause(conditions, causes):
    """The first cause whose condition holds on each row, or None where none does."""
    return pd.Series(np.select(conditions, causes, default=None), index=conditions[0].index, dtype=object)


def read_statement(path):
    """The custodian's positions, one row per line of the statement, with the line number, the cleaned
    ticker and a duplicate flag. Raises AssertionError if the control total disagrees with the rows."""
    statement = pd.read_csv(path, skiprows=2, thousands=",", dtype={"Ticker": str})
    statement["line"] = statement.index + 4  # two lines of preamble, then the header on line 3

    total_row = statement["Account"] == "TOTAL"
    positions = statement[~total_row].copy()
    positions["ticker"] = positions["Ticker"].str.strip().str.upper()
    positions["duplicate"] = positions.duplicated(["Account", "ticker"])
    control_total = statement.loc[total_row, "Quantity"].sum()
    counted = positions.loc[~positions["duplicate"], "Quantity"].sum()
    assert counted == control_total, (
        f"the custodian's control total is {control_total:,} but its positions add up to {counted:,}"
    )
    return positions


def reconcile_positions(path, holdings):
    """Compare the custodian's position statement with our holdings book.

    Returns one row per discrepancy (line, account_id, ticker, cause). Raises AssertionError if the
    statement's control total disagrees with its own positions.
    """
    positions = read_statement(path)
    ours = holdings.rename(columns={"quantity": "our_quantity", "market_value": "our_market_value"})
    merged = positions.merge(
        ours[["account_id", "ticker", "our_quantity", "our_market_value"]],
        left_on=["Account", "ticker"],
        right_on=["account_id", "ticker"],
        how="left",
        indicator=True,
    )
    market_value = pd.to_numeric(merged["Market Value"], errors="coerce")
    price = pd.to_numeric(merged["Price"], errors="coerce")
    cause = first_cause(
        [
            merged["duplicate"],
            merged["_merge"] == "left_only",
            merged["Quantity"] != merged["our_quantity"],
            price.isna(),
            market_value.isna() | ((market_value - merged["our_market_value"]).abs() >= HALF_CENT),
            merged["Ticker"] != merged["ticker"],
        ],
        ["duplicate", "not in our books", "quantity", "missing price", "market value", "ticker format"],
    )
    found = pd.DataFrame(
        {"line": merged["line"], "account_id": merged["Account"], "ticker": merged["ticker"], "cause": cause}
    ).dropna(subset=["cause"])

    listed = pd.MultiIndex.from_frame(positions[["Account", "ticker"]])
    keys = pd.MultiIndex.from_frame(holdings[["account_id", "ticker"]])
    absent = holdings.loc[~keys.isin(listed), ["account_id", "ticker"]].sort_values(["account_id", "ticker"])
    absent = absent.assign(line=np.nan, cause="missing at custodian")

    result = pd.concat([found, absent[["line", "account_id", "ticker", "cause"]]], ignore_index=True)
    result["line"] = result["line"].astype("Int64")
    return result


def split_factors(dates, tickers, actions):
    """For each date and ticker, the product of the ratios of that ticker's splits still to come."""
    factor = pd.Series(1.0, index=dates.index)
    effective = pd.to_datetime(actions["effective_date"])
    for ticker, when, ratio in zip(actions["ticker"], effective, actions["ratio"]):
        factor[(tickers == ticker) & (dates < when)] *= ratio
    return factor


def reconcile_prices(path, prices, actions):
    """Compare the vendor's price feed with the price master, one row per discrepancy and its cause."""
    feed = pd.read_csv(path, parse_dates=["date"])
    master = prices.assign(date=pd.to_datetime(prices["date"]))
    tickers = feed["ticker"].unique()
    first, last = feed["date"].min(), feed["date"].max()
    master = master[master["ticker"].isin(tickers) & master["date"].between(first, last)]

    # The feed's previous delivered close for each ticker, for the stale test.
    delivered = feed.dropna(subset=["close"]).sort_values("date")
    delivered = delivered.assign(previous_close=delivered.groupby("ticker")["close"].shift(1))

    both = master[["date", "ticker", "close"]].merge(
        feed[["date", "ticker", "close"]],
        on=["date", "ticker"],
        how="outer",
        suffixes=("_master", "_feed"),
        indicator=True,
    )
    both = both.merge(delivered[["date", "ticker", "previous_close"]], on=["date", "ticker"], how="left")
    feed_close, master_close = both["close_feed"], both["close_master"]

    factor = split_factors(both["date"], both["ticker"], actions)
    out_by_power = np.zeros(len(both), dtype=bool)
    for power in POWERS_OF_TEN:
        out_by_power |= ((feed_close / (master_close * power) - 1).abs() < 0.01).to_numpy()

    cause = first_cause(
        [
            both["_merge"] == "right_only",
            both["_merge"] == "left_only",
            feed_close.isna(),
            (factor != 1.0) & ((feed_close / factor - master_close).abs() < HALF_CENT),
            pd.Series(out_by_power, index=both.index),
            (feed_close == both["previous_close"]) & ((feed_close - master_close).abs() >= HALF_CENT),
            (feed_close - master_close).abs() >= HALF_CENT,
        ],
        ["not in master", "missing row", "missing close", "unadjusted split", "fat finger", "stale", "other"],
    )
    result = pd.DataFrame(
        {"date": both["date"], "ticker": both["ticker"], "feed_close": feed_close, "master_close": master_close,
         "cause": cause}
    ).dropna(subset=["cause"])
    return result.sort_values(["date", "ticker"]).reset_index(drop=True)


def parse_amount(text):
    """'USD -12,500.00' or '-12500.00' as a float."""
    return pd.to_numeric(text.str.replace(r"^[A-Z]{3}\s+", "", regex=True).str.replace(",", "", regex=False))


def reconcile_transactions(path, transactions):
    """Compare the custodian's transaction export with our transactions for the same month."""
    export = pd.read_csv(path, dtype={"amount": str})
    export["line"] = export.index + 2  # the header is line 1
    export["date"] = pd.to_datetime(export["timestamp"], utc=True).dt.tz_convert(None).dt.normalize()
    export["amount_value"] = parse_amount(export["amount"])

    ours = transactions.assign(date=pd.to_datetime(transactions["date"]))
    months = export["date"].dt.to_period("M").unique()
    ours = ours[ours["date"].dt.to_period("M").isin(months)]

    merged = export.merge(
        ours[["transaction_id", "type", "date", "amount"]].rename(
            columns={"type": "our_type", "date": "our_date", "amount": "our_amount"}
        ),
        on="transaction_id",
        how="left",
        indicator=True,
    )
    difference = (merged["amount_value"] - merged["our_amount"]).abs()
    flipped = (merged["amount_value"] + merged["our_amount"]).abs() < HALF_CENT
    cause = first_cause(
        [
            merged["transaction_id"].duplicated(),
            merged["_merge"] == "left_only",
            (merged["our_type"] == "FEE") & flipped & (difference >= HALF_CENT),
            difference >= HALF_CENT,
            merged["date"] != merged["our_date"],
        ],
        ["duplicate", "not in our books", "fee sign", "amount", "date"],
    )
    found = pd.DataFrame({"line": merged["line"], "transaction_id": merged["transaction_id"], "cause": cause})
    found = found.dropna(subset=["cause"])

    absent = ours.loc[~ours["transaction_id"].isin(export["transaction_id"]), ["transaction_id"]]
    absent = absent.sort_values("transaction_id").assign(line=np.nan, cause="missing from export")
    result = pd.concat([found, absent[["line", "transaction_id", "cause"]]], ignore_index=True)
    result["line"] = result["line"].astype("Int64")
    return result


if __name__ == "__main__":
    holdings = pd.read_csv("holdings.csv")
    prices = pd.read_csv("prices.csv")
    transactions = pd.read_csv("transactions.csv")
    actions = pd.read_csv("corporate_actions.csv")

    positions = reconcile_positions("custodian_positions_2026-10-31.csv", holdings)
    feed = reconcile_prices("prices_feed_with_gaps.csv", prices, actions)
    trades = reconcile_transactions("transactions_export.csv", transactions)
    for name, table in [("positions", positions), ("prices", feed), ("transactions", trades)]:
        print(f"{name}: {len(table)} discrepancies")
        print(table["cause"].value_counts().to_string(), end="\n\n")
