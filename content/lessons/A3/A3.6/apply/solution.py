import pandas as pd


def price_table(feed):
    """Closes on every business day from the first date to the last, one column per ticker."""
    for column in ["date", "ticker", "close"]:
        if column not in feed.columns:
            raise ValueError(f"the feed has no {column!r} column")
    rows = feed.copy()
    rows["date"] = pd.to_datetime(rows["date"])
    table = rows.pivot(index="date", columns="ticker", values="close")
    # a day on which no row arrived at all would otherwise vanish without trace
    calendar = pd.bdate_range(table.index.min(), table.index.max(), name="date")
    return table.reindex(calendar)


def adjust_split(table, ticker, split_date, ratio):
    """A copy with `ticker`'s closes before `split_date` divided by `ratio`, so every close is for one share."""
    adjusted = table.copy()
    before = adjusted.index < pd.Timestamp(split_date)
    adjusted.loc[before, ticker] = adjusted.loc[before, ticker] / ratio   # NaN / ratio stays NaN
    return adjusted


def run_lengths(flags):
    """For one boolean column: the length of the run of True values each cell belongs to (0 where False)."""
    run_id = (~flags).cumsum()                       # a new id each time the flag switches off
    return flags.groupby(run_id).transform("sum").where(flags, 0)


def missing_summary(table):
    """One row per ticker: missing (count) and longest_gap (longest run of consecutive missing days)."""
    missing = table.isna()
    longest = missing.apply(lambda column: run_lengths(column).max())
    summary = pd.DataFrame({"missing": missing.sum(), "longest_gap": longest})
    return summary.astype("int64").sort_index()


def stale_to_missing(table, min_repeats=3):
    """A copy in which closes repeated as part of a run of at least min_repeats repeats become NaN."""
    repeats = table.eq(table.shift())               # NaN never equals anything, so gaps break a run
    stale = repeats.apply(lambda column: run_lengths(column) >= min_repeats)
    return table.mask(stale)


def fill_gaps(table, limit=2):
    """(filled, audit): forward-fill at most `limit` days; audit lists every filled cell (date, ticker, close)."""
    filled = table.ffill(limit=limit)               # forwards only: never borrow a price from the future
    was_filled = table.isna() & filled.notna()
    audit = filled.where(was_filled).stack().rename("close").reset_index()
    audit.columns = ["date", "ticker", "close"]
    audit = audit.sort_values(["date", "ticker"]).reset_index(drop=True)
    return filled, audit


# Scratch area: Dev's order of work.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
print(feed.shape, "rows; empty closes in the long file:", int(feed["close"].isna().sum()))
table = price_table(feed)
print("missing closes in the table:", int(table.isna().sum().sum()))
table = adjust_split(table, "NGB", "2026-05-18", 2)
print("NGB on the split date:", round(table["NGB"].pct_change(fill_method=None).loc["2026-05-18"], 6))
cleaned = stale_to_missing(table)
print(missing_summary(cleaned))
filled, audit = fill_gaps(cleaned)
print(len(audit), "cells filled;", int(filled.isna().sum().sum()), "left empty")
print(audit.tail())
