import numpy as np
import pandas as pd


# The firm's two functions, as Tobias has approved them. Leave them as they are; write their tests below.
def adjust_for_split(closes, ticker, split_date, ratio):
    """A copy of a table of closes (dates x tickers) with one share restated for a split.

    Every close of `ticker` dated before `split_date` is divided by `ratio`, the number of new shares per
    old share (2.0 for a 2-for-1 split). Closes on and after the split date, and every other share, are
    unchanged. The table passed in is not modified.
    """
    adjusted = closes.copy()
    before = adjusted.index < pd.Timestamp(split_date)
    adjusted.loc[before, ticker] = adjusted.loc[before, ticker] / ratio
    return adjusted


def daily_returns(closes):
    """Simple daily returns of a table of closes, as decimals (0.01 means 1%).

    Each return is measured against the previous row's close. The first row has no previous close and is
    NaN, as is any return next to a missing close.
    """
    return closes / closes.shift(1) - 1


# Five trading days around Northgate's split on Monday 18 May 2026, for your hand-made tables.
DAYS = pd.to_datetime(["2026-05-13", "2026-05-14", "2026-05-15", "2026-05-18", "2026-05-19"])


# Your tests: plain functions whose names start with test_ and which take no arguments.
