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


def split_table():
    """Northgate splits 2-for-1 on 18 May; Juniper Foods does not."""
    return pd.DataFrame(
        {"NGB": [400.0, 440.0, 418.0, 209.0, 211.09], "JNF": [130.0, 131.3, 129.987, 132.5, 130.0]},
        index=DAYS,
    )


def test_daily_returns_by_hand():
    # arrange: 100 -> 110 -> 99 -> 99 -> 108.9 and 50 -> 50 -> 55 -> 44 -> 44
    closes = pd.DataFrame(
        {"NGB": [100.0, 110.0, 99.0, 99.0, 108.9], "JNF": [50.0, 50.0, 55.0, 44.0, 44.0]}, index=DAYS
    )
    expected = pd.DataFrame(
        {"NGB": [np.nan, 0.10, -0.10, 0.0, 0.10], "JNF": [np.nan, 0.0, 0.10, -0.20, 0.0]}, index=DAYS
    )
    # act
    result = daily_returns(closes)
    # assert
    pd.testing.assert_frame_equal(result, expected)


def test_first_day_has_no_return():
    result = daily_returns(split_table())
    assert result.iloc[0].isna().all(), "the first row has no previous close, so its returns must be missing"


def test_split_divides_earlier_closes_only():
    expected = pd.DataFrame(
        {"NGB": [200.0, 220.0, 209.0, 209.0, 211.09], "JNF": [130.0, 131.3, 129.987, 132.5, 130.0]},
        index=DAYS,
    )
    pd.testing.assert_frame_equal(adjust_for_split(split_table(), "NGB", "2026-05-18", 2.0), expected)


def test_no_loss_on_the_split_day():
    returns = daily_returns(adjust_for_split(split_table(), "NGB", "2026-05-18", 2.0))
    # 220 / 200 - 1, 209 / 220 - 1, 209 / 209 - 1, 211.09 / 209 - 1
    np.testing.assert_allclose(returns["NGB"].iloc[1:], [0.10, -0.05, 0.0, 0.01])


def test_table_given_is_not_modified():
    closes = split_table()
    before = closes.copy()
    adjust_for_split(closes, "NGB", "2026-05-18", 2.0)
    pd.testing.assert_frame_equal(closes, before)
