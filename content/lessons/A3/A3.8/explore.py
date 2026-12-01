# Explore: break things, run, read what Python and pandas tell you. Nothing here is graded.
import numpy as np
import pandas as pd

feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])


def to_wide(feed):
    """One row per date, one column per ticker."""
    return feed.pivot(index="date", columns="ticker", values="close")


def adjust_split(closes, ticker, split_date, ratio):
    """A copy of closes in which ticker's closes before split_date are divided by ratio."""
    adjusted = closes.copy()
    before = adjusted.index < pd.Timestamp(split_date)
    adjusted.loc[before, ticker] = adjusted.loc[before, ticker] / ratio
    return adjusted


def daily_returns(closes):
    """Simple daily returns as decimals; the first row is NaN."""
    return closes / closes.shift(1) - 1


# The pipeline as it ran for last quarter's pack.
closes = to_wide(feed)
returns = daily_returns(closes)
print("closes:", closes.shape, "  returns:", returns.shape)
print("Northgate's returns around its split:")
print(returns.loc["2026-05-14":"2026-05-19", "NGB"].round(4))

# A hand-made table whose answer you can check in your head: 200, 202, 101, 102.
tiny = pd.DataFrame(
    {"NGB": [200.0, 202.0, 101.0, 102.0]},
    index=pd.to_datetime(["2026-05-14", "2026-05-15", "2026-05-18", "2026-05-19"]),
)
expected = pd.DataFrame({"NGB": [np.nan, 0.01, -0.5, 102 / 101 - 1]}, index=tiny.index)
pd.testing.assert_frame_equal(daily_returns(tiny), expected)
print("daily_returns gives the hand-worked answer on the tiny table")
