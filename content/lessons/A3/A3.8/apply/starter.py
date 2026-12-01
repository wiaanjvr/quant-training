import numpy as np
import pandas as pd


# Dev's cleaning step, which every chart in the pack now goes through. It has one defect.
def prepare_closes(feed, splits, limit=2):
    """Turn the vendor's long feed into a table of split-adjusted closes, one column per share.

    feed    columns date (dates), ticker, close (float, may be missing) and volume
    splits  columns ticker, effective_date (dates) and ratio (new shares per old share)

    Returns a table indexed by date, in date order, with one column per ticker, in which:
      - every close of a share dated before one of its splits is divided by that split's ratio;
      - a missing close is filled with the share's last earlier close, for at most `limit` days in a row;
        a longer gap stays missing beyond `limit` days. A close is never filled from a later one.
    A date on which a share has no row at all counts as a missing close. Neither input is modified.
    """
    closes = feed.pivot(index="date", columns="ticker", values="close").sort_index()
    for ticker, day, ratio in zip(splits["ticker"], splits["effective_date"], splits["ratio"]):
        if ticker in closes.columns:
            before = closes.index <= day
            closes.loc[before, ticker] = closes.loc[before, ticker] / ratio
    return closes.ffill(limit=limit)


# Naledi's chart data.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
splits = pd.read_csv("corporate_actions.csv", parse_dates=["effective_date"])
closes = prepare_closes(feed, splits)
print(closes.loc["2026-05-13":"2026-05-20", "NGB"])


# Your tests: plain functions whose names start with test_ and which take no arguments.
