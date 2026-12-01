# The data desk audit, part 2: repair the feed and correct the returns.

import numpy as np
import pandas as pd

# ---- Part 1: reference solution ------------------------------------------------------------------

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


# ---- Part 2 --------------------------------------------------------------------------------------

AUDIT_ORDER = ["missing row", "missing close", "stale", "fat finger", "unadjusted split"]


def keying_errors(closes):
    """For one ticker's delivered closes (missing days dropped): the power of ten each close is out by
    against both of its neighbours, or 1.0 where it is not a keying error."""
    before = closes / closes.shift(1)
    after = closes / closes.shift(-1)
    power = pd.Series(1.0, index=closes.index)
    for factor in POWERS_OF_TEN:
        out = (before / factor).between(0.5, 2.0) & (after / factor).between(0.5, 2.0)
        power[out] = factor
    return power


def stale_repeats(closes):
    """For one ticker's delivered closes (missing days dropped): True for each repeat in a run of four or
    more identical closes. The first close of a run is genuine."""
    run = (closes != closes.shift(1)).cumsum()
    length = closes.groupby(run).transform("size")
    return run.duplicated() & (length >= 4)


def repair_prices(feed, actions):
    """Repair the vendor's feed from the feed itself and the corporate actions calendar.

    Returns (repaired, audit): a close for every business day and ticker, and one row for every close
    that is an estimate or differs from the close as delivered.
    """
    feed = feed.assign(date=pd.to_datetime(feed["date"]))
    tickers = sorted(feed["ticker"].unique())
    calendar = pd.bdate_range(feed["date"].min(), feed["date"].max(), name="date")
    grid = pd.MultiIndex.from_product([calendar, tickers], names=["date", "ticker"])
    has_row = pd.Series(grid.isin(pd.MultiIndex.from_frame(feed[["date", "ticker"]])), index=grid).unstack()
    delivered = feed.pivot(index="date", columns="ticker", values="close").reindex(index=calendar, columns=tickers)

    factor = pd.DataFrame(1.0, index=calendar, columns=tickers)
    for ticker, when, ratio in zip(actions["ticker"], pd.to_datetime(actions["effective_date"]), actions["ratio"]):
        if ticker in factor.columns:
            factor.loc[factor.index < when, ticker] *= ratio
    adjusted = delivered / factor

    power = pd.DataFrame(1.0, index=calendar, columns=tickers)
    stale = pd.DataFrame(False, index=calendar, columns=tickers)
    for ticker in tickers:
        closes = adjusted[ticker].dropna()
        power.loc[closes.index, ticker] = keying_errors(closes)
        as_delivered = delivered[ticker].dropna()
        stale.loc[as_delivered.index, ticker] = stale_repeats(as_delivered)
    unknown = delivered.isna() | stale
    repaired = (adjusted / power).mask(unknown).interpolate(method="linear", limit_direction="both")

    causes = [~has_row, has_row & delivered.isna(), stale, power != 1.0, factor != 1.0]
    cause = pd.DataFrame(np.select([c.to_numpy() for c in causes], AUDIT_ORDER, default=""), index=calendar,
                         columns=tickers)
    audit = pd.DataFrame({
        "date": np.repeat(calendar, len(tickers)),
        "ticker": np.tile(tickers, len(calendar)),
        "feed_close": delivered.to_numpy().ravel(),
        "repaired_close": repaired.to_numpy().ravel(),
        "cause": cause.to_numpy().ravel(),
    })
    audit = audit[audit["cause"] != ""].sort_values(["date", "ticker"]).reset_index(drop=True)
    return repaired, audit


def valuation(transactions, prices, accounts):
    """Daily value and external flows of each account, in its own currency.

    `prices` is a wide table of closes (business days by ticker). Returns (values, flows), each indexed
    like `prices` with one column per account in the order given.
    """
    accounts = list(accounts)
    dates = prices.index
    tx = transactions.assign(date=pd.to_datetime(transactions["date"]))
    tx = tx[tx["account_id"].isin(accounts)].sort_values("date")

    cash = tx.pivot_table(index="date", columns="account_id", values="amount", aggfunc="sum", fill_value=0.0)
    cash = cash.reindex(columns=accounts, fill_value=0.0).cumsum()
    cash = cash.reindex(dates, method="ffill").fillna(0.0)

    trades = tx[tx["type"].isin(["BUY", "SELL"])]
    invested = pd.DataFrame(0.0, index=dates, columns=accounts)
    if len(trades):
        signed = trades["quantity"].where(trades["type"] == "BUY", -trades["quantity"])
        held = (
            trades.assign(signed=signed)
            .pivot_table(index="date", columns=["account_id", "ticker"], values="signed", aggfunc="sum", fill_value=0.0)
            .cumsum()
            .reindex(dates, method="ffill")
            .fillna(0.0)
        )
        closes = prices[held.columns.get_level_values("ticker")].to_numpy()
        market = held * closes
        invested = market.T.groupby(level="account_id").sum().T.reindex(columns=accounts, fill_value=0.0)
    values = cash + invested

    moves = tx[tx["type"].isin(["DEPOSIT", "WITHDRAWAL"])]
    flows = moves.pivot_table(index="date", columns="account_id", values="amount", aggfunc="sum")
    flows = flows.reindex(index=dates, columns=accounts).fillna(0.0)
    return values, flows


# ---- The reporting system's return code, corrected -----------------------------------------------

def daily_returns(values, flows):
    """Daily time-weighted returns: each close's value net of that day's flows, over the previous close's
    value. A day after a close with no value is not measured (NaN)."""
    previous = values.shift(1)
    returns = (values - flows) / previous.where(previous != 0) - 1
    return returns.iloc[1:]


def monthly_returns(values, flows):
    """Monthly time-weighted returns: each calendar month's daily returns, compounded. A month with no
    measured day is NaN."""
    daily = daily_returns(values, flows)
    return (1 + daily).resample("ME").prod(min_count=1) - 1


def period_returns(transactions, prices, accounts):
    """Each account's time-weighted return over the whole of `prices`' dates, as a decimal."""
    values, flows = valuation(transactions, prices, accounts)
    return (1 + daily_returns(values, flows)).prod() - 1


if __name__ == "__main__":
    feed = pd.read_csv("prices_feed_with_gaps.csv")
    actions = pd.read_csv("corporate_actions.csv")
    repaired, audit = repair_prices(feed, actions)
    found = reconcile_prices("prices_feed_with_gaps.csv", pd.read_csv("prices.csv"), actions)
    agree = audit[["date", "ticker", "cause"]].equals(found[["date", "ticker", "cause"]])
    print(len(audit), "repairs; the same cells and causes as the reconciliation:", agree)

    # Every share outside the vendor's twelve is priced from the master in all three versions.
    master = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    master = master.loc[repaired.index]
    delivered = feed.assign(date=pd.to_datetime(feed["date"])).pivot(index="date", columns="ticker", values="close")
    as_delivered = master.copy()
    as_delivered[repaired.columns] = delivered.reindex(repaired.index).ffill()  # what the reports did
    from_repair = master.copy()
    from_repair[repaired.columns] = repaired

    transactions = pd.read_csv("transactions.csv")
    accounts = pd.read_csv("accounts.csv")["account_id"].tolist()
    returns = pd.DataFrame({
        "as delivered": period_returns(transactions, as_delivered, accounts),
        "repaired": period_returns(transactions, from_repair, accounts),
        "master": period_returns(transactions, master, accounts),
    })
    returns["delivered error (bp)"] = (returns["as delivered"] - returns["master"]) * 10_000
    returns["repair error (bp)"] = (returns["repaired"] - returns["master"]) * 10_000
    print(returns[returns["delivered error (bp)"].abs() >= 1].round(4).to_string())
    print("Largest repair error:", round(returns["repair error (bp)"].abs().max(), 2), "bp")
