# Assessment: the quarter that would not reconcile.
# The quarterly report, as it ran for last quarter's pack. It has three defects. Find them, fix them, and
# write the tests that would have caught them.
import numpy as np
import pandas as pd


def load_closes(feed):
    """Closes from the vendor's long feed as a table: one row per date, in date order, one column per ticker."""
    return feed.pivot(index="date", columns="ticker", values="close").sort_index()


def adjust_splits(closes, splits):
    """A copy of `closes` in which every close dated before a split of its share is divided by the split's
    ratio. `splits` has the columns ticker, effective_date and ratio (new shares per old share). `closes`
    itself is not modified."""
    adjusted = closes
    for ticker, day, ratio in zip(splits["ticker"], splits["date"], splits["ratio"]):
        if ticker in adjusted.columns:
            before = adjusted.index < day
            adjusted.loc[before, ticker] = adjusted.loc[before, ticker] / ratio
    return adjusted


def fill_gaps(closes, limit=2):
    """Fill a missing close with the share's last earlier close, for at most `limit` days in a row."""
    return closes.ffill(limit=limit)


def quarter_returns(closes):
    """Each share's return over each calendar quarter, as a decimal: the quarter's last close divided by the
    previous quarter's last close, minus one. One row per quarter, labelled with the quarter's last calendar
    day. The first quarter has no previous quarter, so its returns are NaN."""
    first = closes.resample("QE").first()
    last = closes.resample("QE").last()
    return last / first - 1


def quarterly_report(closes, splits):
    """Quarterly returns of every share in a table of raw closes: adjusted for splits, short gaps filled."""
    adjusted = adjust_splits(closes, splits)
    filled = fill_gaps(adjusted)
    return quarter_returns(filled)


# Tobias's run for the pack.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
splits = pd.read_csv("corporate_actions.csv", parse_dates=["effective_date"])
closes = load_closes(feed)
report = quarterly_report(closes, splits)
print(report.round(4))
