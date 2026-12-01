import numpy as np
import pandas as pd


# The firm's function. Leave it as it is; write its tests below.
def daily_fees(values, annual_bps):
    """The management fee accrued on each day, from that day's portfolio value.

    values      Series of end-of-day portfolio values, indexed by date, in the account's currency
    annual_bps  the annual fee rate in basis points (100 bp is 1% a year)

    Each day's fee is that day's value x annual_bps / 10,000 / 365. A day with no value (NaN) has no fee
    (NaN), so that the gap is visible on the statement. Returns a Series with the same index.
    """
    return values * annual_bps / 10_000 / 365


DAYS = pd.to_datetime(["2026-11-24", "2026-11-25", "2026-11-26"])


def test_each_day_is_charged_on_its_own_value():
    # 3,650,000 x 0.01 / 365 = 100; 7,300,000 gives 200; 1,825,000 gives 50
    values = pd.Series([3_650_000.0, 7_300_000.0, 1_825_000.0], index=DAYS)
    expected = pd.Series([100.0, 200.0, 50.0], index=DAYS)
    pd.testing.assert_series_equal(daily_fees(values, 100), expected)


def test_a_day_with_no_value_has_no_fee():
    values = pd.Series([3_650_000.0, np.nan, 3_650_000.0], index=DAYS)
    expected = pd.Series([100.0, np.nan, 100.0], index=DAYS)
    pd.testing.assert_series_equal(daily_fees(values, 100), expected)


def test_another_rate():
    # 3,650,000 x 0.0045 / 365 = 45
    values = pd.Series([3_650_000.0], index=DAYS[:1])
    expected = pd.Series([45.0], index=DAYS[:1])
    pd.testing.assert_series_equal(daily_fees(values, 45), expected)
