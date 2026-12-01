import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

EXPECTED = {
    "2024-03-31": -0.17098909446041988,
    "2024-06-30": -0.003370529140351519,
    "2024-09-30": 0.039663777252429755,
    "2024-12-31": -0.04205617315142318,
    "2025-03-31": 0.12882842291504115,
    "2025-06-30": -0.03196066978193146,
    "2025-09-30": 0.09662399308104641,
    "2025-12-31": -0.017112201384749448,
    "2026-03-31": 0.06769982925759699,
    "2026-06-30": -0.021208546336348166,
    "2026-09-30": 0.00813334761802742,
}


def levels():
    frame = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
    return frame.loc[:"2026-09-30"].copy()


def as_series(value, what):
    if not isinstance(value, pd.Series):
        raise CheckFailed(f"`{what}` should return a Series, but it returned a {type(value).__name__}.")
    if not isinstance(value.index, pd.DatetimeIndex):
        raise CheckFailed(f"The index of `{what}` should hold dates, but it is a {type(value.index).__name__}.")
    return value


@check(
    "Eleven quarterly returns, labelled with calendar quarter-ends",
    concept="ds.pandas_resample",
    feedback="`resample(\"QE\")` groups the levels by calendar quarter and labels each group with the "
    "quarter's last calendar day; `.last()` keeps the quarter's final level. The first quarter has no "
    "earlier quarter-end to measure from, so it is dropped.",
)
def labels(s):
    result = as_series(s.call("quarterly_returns", levels()), "quarterly_returns(levels)")
    got = [str(day.date()) for day in result.index]
    expect.equal(got, list(EXPECTED), what="the dates of quarterly_returns(levels)")


@check(
    "Each return runs from one quarter's last level to the next quarter's",
    concept="ds.pandas_pct_change",
    feedback="A quarter's return is its last level divided by the previous quarter's last level, minus "
    "one. The first level of a quarter, or an average of the quarter's levels, gives a different number.",
)
def values(s):
    result = as_series(s.call("quarterly_returns", levels()), "quarterly_returns(levels)")
    if len(result) != len(EXPECTED):
        raise CheckFailed(f"`quarterly_returns(levels)` has {len(result)} values; it should have {len(EXPECTED)}.")
    for (day, want), got in zip(EXPECTED.items(), result.to_numpy(dtype=float)):
        expect.close(float(got), want, rel=1e-9, what=f'quarterly_returns(levels)["{day}"]')


@check(
    "The four quarters of 2025 compound to the year's return",
    category="numerical",
    concept="ds.pandas_pct_change",
    feedback="Quarterly returns measured from quarter-end to quarter-end chain exactly: the product of one "
    "plus each quarter's return is one plus the year's return.",
)
def compounding(s):
    data = levels()
    result = as_series(s.call("quarterly_returns", data), "quarterly_returns(levels)")
    year = result.loc["2025"]
    chained = float(np.prod(1 + year.to_numpy(dtype=float)) - 1)
    whole = float(data.loc["2025-12-31"] / data.loc["2024-12-31"] - 1)
    expect.close(chained, whole, rel=1e-9, what="the four quarters of 2025, compounded")


@check(
    "A quarter with no level gives NaN, not 0.0, and the input is unchanged",
    category="edge",
    concept="ds.pandas_pct_change",
    feedback="Plain `pct_change()` fills a missing quarter-end from the quarter before, inventing a flat "
    "quarter and a return that spans two. `pct_change(fill_method=None)` leaves both missing.",
)
def missing_quarter(s):
    days = pd.bdate_range("2025-01-01", "2025-12-31")
    data = pd.Series(np.linspace(1000.0, 1100.0, len(days)), index=days, name="level")
    data[(data.index >= "2025-04-01") & (data.index <= "2025-06-30")] = np.nan
    before = data.copy()
    try:
        result = s.fn("quarterly_returns")(data)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`quarterly_returns(levels)` raised {type(error).__name__}: {error}") from None
    expect.true(data.equals(before), "`quarterly_returns` changed the levels it was given.")
    result = as_series(result, "quarterly_returns(levels)")
    values = [float(v) for v in result.to_numpy(dtype=float)]
    expect.true(
        len(values) == 3 and math.isnan(values[0]) and math.isnan(values[1]) and not math.isnan(values[2]),
        "For a year with no levels at all in the second quarter, `quarterly_returns` should give NaN for the "
        f"second and third quarters and a number for the fourth; it gave {values}.",
    )
