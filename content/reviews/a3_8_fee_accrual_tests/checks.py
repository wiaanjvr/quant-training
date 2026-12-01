import inspect

import pandas as pd
from qcheck import CheckFailed, check


def correct(values, annual_bps):
    return values * annual_bps / 10_000 / 365


def per_cent(values, annual_bps):
    return values * annual_bps / 100 / 365


def year_of_360(values, annual_bps):
    return values * annual_bps / 10_000 / 360


def previous_day(values, annual_bps):
    return values.shift(1) * annual_bps / 10_000 / 365


def running_total(values, annual_bps):
    return (values * annual_bps / 10_000 / 365).cumsum()


def missing_as_zero(values, annual_bps):
    return (values * annual_bps / 10_000 / 365).fillna(0.0)


def runnable(s):
    tests = s.tests()
    if not tests:
        raise CheckFailed("I could not find any test functions. A test is a function whose name starts with `test_`.")
    for name, test in tests.items():
        if any(p.default is inspect.Parameter.empty for p in inspect.signature(test).parameters.values()):
            raise CheckFailed(f"`{name}` takes an argument. Each test is called with none: build its data inside it.")


@check(
    "Your tests pass against the firm's function",
    concept="se.unit_tests",
    feedback="Work each expected fee out from the docstring: value x basis points / 10,000 / 365. Compare with "
    "`pd.testing.assert_series_equal`, which treats a missing value in the same place as a match and allows "
    "for float rounding; `==` does neither.",
)
def sound(s):
    runnable(s)
    values = pd.Series([3_650_000.0, float("nan"), 1_000_000.0], index=pd.to_datetime(["2026-11-24", "2026-11-25", "2026-11-26"]))
    if not s.fn("daily_fees")(values, 70).equals(correct(values, 70)):
        raise CheckFailed("`daily_fees` no longer gives the firm's fees. Leave the function as it was given.")
    failed = [(name, message) for name, passed, message in s.run_tests({"daily_fees": correct}) if not passed]
    if failed:
        raise CheckFailed(f"`{failed[0][0]}` fails against the firm's function ({failed[0][1].strip()[:300]}).")
    if len(s.tests()) < 3:
        raise CheckFailed(f"I found {len(s.tests())} test functions. Camille asked for at least three.")


@check(
    "Your tests notice basis points read as per cent, and a 360-day year",
    concept="ds.testing_helpers",
    feedback="Assert specific fees worked out by hand, not just that a fee is positive. A 360-day year is only "
    "1.4% out, which the default tolerance of `assert_series_equal` still notices.",
)
def catches_units(s):
    runnable(s)
    s.expect_tests_catch("daily_fees", per_cent, "divides by 100 instead of 10,000")
    s.expect_tests_catch("daily_fees", year_of_360, "uses a 360-day year")


@check(
    "Your tests notice a fee charged on the previous day's value, and a running total",
    category="edge",
    concept="se.unit_tests",
    feedback="Use different values on different days, and more than one day. With the same value every day, "
    "yesterday's value is today's; with a single day, a running total equals the daily fee.",
)
def catches_days(s):
    runnable(s)
    s.expect_tests_catch("daily_fees", previous_day, "charges each day on the previous day's value")
    s.expect_tests_catch("daily_fees", running_total, "returns the running total instead of each day's fee")


@check(
    "Your tests notice a missing value charged as a fee of zero",
    category="edge",
    concept="ds.testing_helpers",
    feedback="Put `np.nan` among the values and expect `np.nan` in the same place among the fees. "
    "`assert_series_equal` matches missing values with missing values, and tells them apart from zeros.",
)
def catches_missing(s):
    runnable(s)
    s.expect_tests_catch("daily_fees", missing_as_zero, "charges a fee of 0.0 on a day with no value")
