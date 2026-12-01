import numpy as np
import pandas as pd


def rolling_scores(returns, window=20, min_periods=15):
    """Each return scored against the median and interquartile range of the share's previous `window` returns."""
    ...


def stale_closes(closes, min_run=4):
    """True where a close repeats the one before it inside a run of at least `min_run` identical closes."""
    ...


def morning_flags(closes, threshold=12.0):
    """One row per flag (date, ticker, check), sorted by date, ticker and check."""
    ...


# Run your price check on the feed here.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
closes = feed.pivot(index="date", columns="ticker", values="close")
