import pandas as pd


def price_table(feed):
    """Closes on every business day from the first date to the last, one column per ticker."""
    ...


def adjust_split(table, ticker, split_date, ratio):
    """A copy with `ticker`'s closes before `split_date` divided by `ratio`."""
    ...


def missing_summary(table):
    """One row per ticker: missing (count) and longest_gap (longest run of consecutive missing days)."""
    ...


def stale_to_missing(table, min_repeats=3):
    """A copy in which closes repeated as part of a run of at least min_repeats repeats become NaN."""
    ...


def fill_gaps(table, limit=2):
    """(filled, audit): forward-fill at most `limit` days; audit lists every filled cell (date, ticker, close)."""
    ...


# Scratch area: Dev's order of work.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
print(feed.shape, "rows; empty closes in the long file:", int(feed["close"].isna().sum()))
