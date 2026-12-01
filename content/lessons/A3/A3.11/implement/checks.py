from datetime import date

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

IYER_OPENING, IYER_CLOSING = 1_662_995.89, 2_263_627.94


def as_date(value):
    return pd.Timestamp(value).date()


def reference_rate(dates, amounts, low=-0.99, high=10.0):
    """Independent route to the money-weighted return: plain bisection on the NPV, dates via datetime."""
    first = as_date(dates[0])
    times = np.array([(as_date(d) - first).days / 365 for d in dates])
    values = np.array(amounts, dtype=float)

    def value_at(rate):
        return float((values * np.exp(-times * np.log1p(rate))).sum())

    lo, hi = low, high
    f_lo = value_at(lo)
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = value_at(mid)
        if (f_mid > 0) == (f_lo > 0):
            lo, f_lo = mid, f_mid
        else:
            hi = mid
    return (lo + hi) / 2


def iyer_flows():
    transactions = pd.read_csv("transactions.csv")
    rows = transactions[
        (transactions["account_id"] == "ACC0033")
        & transactions["type"].isin(["DEPOSIT", "WITHDRAWAL"])
        & (transactions["date"] >= "2026-01-01")
    ]
    dates = ["2025-12-31", *rows["date"], "2026-10-30"]
    amounts = [-IYER_OPENING, *(-rows["amount"]).tolist(), IYER_CLOSING]
    return dates, amounts


def as_array(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, np.ndarray):
        raise CheckFailed(
            f"`{what}` should return a NumPy array, but it returned a {type(value).__name__}. "
            "Convert the result with `.to_numpy(dtype=float)` or `np.asarray(..., dtype=float)`."
        )
    return value


@check(
    "year_fractions: days from the first date over 365, from text or Timestamps",
    concept="fin.money_weighted_return",
    feedback="Each element is (that date minus the first date) in calendar days, divided by 365. "
    "`pd.to_datetime` accepts text and Timestamps alike, and the difference of two dates has `.days`.",
)
def fractions(s):
    text = ["2025-01-01", "2025-07-02", "2026-01-01"]
    got = as_array(s.call("year_fractions", text), 'year_fractions(["2025-01-01", "2025-07-02", "2026-01-01"])')
    expect.seq_close(got, [0.0, 182 / 365, 1.0], tol=1e-12, what='year_fractions(["2025-01-01", "2025-07-02", "2026-01-01"])')
    stamps = [pd.Timestamp("2026-03-31"), pd.Timestamp("2026-04-30"), pd.Timestamp("2027-03-31")]
    got = as_array(s.call("year_fractions", stamps), "year_fractions([Timestamp('2026-03-31'), ...])")
    expect.seq_close(got, [0.0, 30 / 365, 1.0], tol=1e-12, what="year_fractions([Timestamp('2026-03-31'), Timestamp('2026-04-30'), Timestamp('2027-03-31')])")


@check(
    "npv discounts each amount by its own time",
    concept="fin.money_weighted_return",
    feedback="The net present value is the sum of amount / (1 + rate) ** time over every flow. At a rate of "
    "zero it is simply the sum of the amounts.",
)
def npv_values(s):
    s.expect_call("npv", 0.10, [0, 1], [-100, 110], returns=0.0, tol=1e-9)
    s.expect_call("npv", 0.0, [0, 0.5, 1], [-100, 20, 90], returns=10.0, tol=1e-9)
    s.expect_call("npv", 0.05, np.array([0.0, 2.0]), np.array([-100.0, 110.25]), returns=0.0, tol=1e-9)
    s.expect_call("npv", 0.20, [0, 1, 2], [-100, 30, 50], returns=-100 + 30 / 1.2 + 50 / 1.44, tol=1e-9)


@check(
    "npv is one vectorised expression, with no loop",
    category="quality",
    concept="ds.numpy_vectorisation",
    feedback="Convert `times` and `amounts` to arrays and let NumPy apply `/` and `**` to every element at "
    "once, then `np.sum`. A loop or comprehension does the same arithmetic one element at a time in Python.",
)
def npv_vectorised(s):
    s.fn("npv")
    expect.true(
        not s.uses_loop(within="npv") and not s.uses_comprehension(within="npv"),
        "`npv` uses a loop or a comprehension. Compute the whole sum on arrays instead.",
    )


@check(
    "money_weighted_return: 1,000,000 in, 1,100,000 out a year later is 0.10",
    concept="fin.money_weighted_return",
    feedback="Paying in is negative and taking out is positive, from the family's point of view, and time is "
    "calendar days over 365. A rate close to 0.10 but not equal to it usually means a different day count.",
)
def one_year(s):
    s.expect_call("money_weighted_return", ["2025-01-01", "2026-01-01"], [-1_000_000, 1_100_000], returns=0.10, tol=1e-9)


@check(
    "money_weighted_return is an annual rate: 1,000 to 1,210 over two years is 0.10",
    concept="fin.compounding",
    feedback="The times are in years, so the rate is per year and compounds: 1.1 squared is 1.21. A result "
    "of 0.21 means the times were not divided by 365, or every flow was treated as one period apart.",
)
def two_years(s):
    s.expect_call("money_weighted_return", ["2024-01-01", "2025-12-31"], [-1_000, 1_210], returns=0.10, tol=1e-9)


@check(
    "The Iyer Family Trust's year: eleven flows, searched with brentq",
    category="numerical",
    concept="ds.scipy_optimize",
    feedback="Build the times once with `year_fractions`, wrap `npv` in a lambda of the rate, and hand "
    "that lambda to `scipy.optimize.brentq` with the bracket `low`, `high`.",
)
def iyer_year(s):
    dates, amounts = iyer_flows()
    expected = reference_rate(dates, amounts)
    got = s.call("money_weighted_return", dates, amounts)
    expect.close(got, expected, tol=1e-8, what="money_weighted_return(iyer_dates, iyer_amounts)")
    expect.true(
        s.uses_call("brentq", within="money_weighted_return"),
        "`money_weighted_return` gives the right rate but does not call `brentq`. The point of this task "
        "is SciPy's root finder: use `brentq(f, low, high)`.",
    )


@check(
    "Two flows on the same day both count",
    category="edge",
    concept="fin.money_weighted_return",
    feedback="A deposit and a withdrawal can share a date. Each is its own amount with the same time; "
    "keep every flow rather than looking flows up by date.",
)
def same_day(s):
    dates = ["2025-01-01", "2025-06-01", "2025-06-01", "2026-01-01"]
    amounts = [-500_000, -100_000, 40_000, 600_000]
    merged = s.call("money_weighted_return", ["2025-01-01", "2025-06-01", "2026-01-01"], [-500_000, -60_000, 600_000])
    got = s.call("money_weighted_return", dates, amounts)
    expect.close(
        got, merged, tol=1e-8,
        what=f"money_weighted_return({dates}, {amounts}), compared with the same flows netted to -60000 on one date,",
    )
    expected = reference_rate(["2025-01-01", "2025-06-01", "2026-01-01"], [-500_000, -60_000, 600_000])
    expect.close(got, expected, tol=1e-8, what=f"money_weighted_return({dates}, {amounts})")


@check(
    "No sign change over the bracket raises ValueError",
    category="edge",
    concept="ds.scipy_optimize",
    feedback="Before calling `brentq`, evaluate the NPV at `low` and at `high`. If their product is positive "
    "there is no root in between, and the function must raise `ValueError` rather than return a number.",
)
def no_sign_change(s):
    f = s.fn("money_weighted_return")
    expect.raises(ValueError, f, ["2025-01-01", "2025-06-30"], [-250_000, -50_000],
                  what='money_weighted_return(["2025-01-01", "2025-06-30"], [-250000, -50000])')
    dates, amounts = iyer_flows()
    expect.raises(ValueError, f, dates, amounts, low=0.5,
                  what="money_weighted_return(iyer_dates, iyer_amounts, low=0.5)")


@check(
    "period_return de-annualises: 21% a year over half a year is 10%",
    concept="fin.compounding",
    feedback="The rate compounds over the period: (1 + annual_rate) ** (days / 365) - 1. Scaling the annual "
    "rate by days / 365 ignores compounding.",
)
def period(s):
    s.expect_call("period_return", 0.21, 182.5, returns=0.10, tol=1e-12)
    s.expect_call("period_return", 0.10, 365, returns=0.10, tol=1e-12)
    s.expect_call("period_return", -0.19, 182.5, returns=-0.10, tol=1e-12)


def correct_mwr(dates, amounts, low=-0.99, high=10.0):
    return reference_rate(dates, amounts, low, high)


def mwr_360(dates, amounts, low=-0.99, high=10.0):
    first = as_date(dates[0])
    times = [(as_date(d) - first).days / 360 for d in dates]
    from scipy.optimize import brentq

    return brentq(lambda r: sum(a / (1 + r) ** t for a, t in zip(amounts, times)), low, high)


def mwr_equal_periods(dates, amounts, low=-0.99, high=10.0):
    from scipy.optimize import brentq

    return brentq(lambda r: sum(a / (1 + r) ** t for t, a in enumerate(amounts)), low, high)


@check(
    "test_single_deposit passes on a correct function and catches two classic faults",
    concept="se.unit_tests",
    feedback="Assert on the exact closed-form value, `1.05 ** (365 / 181) - 1`, within a small tolerance. "
    "A test that only checks the sign or the type of the result would pass on both faulty versions.",
)
def unit_test(s):
    s.fn("test_single_deposit")
    outcomes = s.run_tests(replace={"money_weighted_return": correct_mwr})
    sound = {name for name, ok, _ in outcomes if ok}
    if "test_single_deposit" not in sound:
        message = next(m for name, ok, m in outcomes if name == "test_single_deposit")
        raise CheckFailed(
            f"`test_single_deposit` fails against a correct `money_weighted_return` ({message}). A test that "
            "fails on correct code asserts something that is not true."
        )
    for faulty, fault in [
        (mwr_360, "counts a year as 360 days"),
        (mwr_equal_periods, "ignores the dates and treats the flows as one year apart, like a spreadsheet's IRR"),
    ]:
        failed = {name for name, ok, _ in s.run_tests(replace={"money_weighted_return": faulty}) if not ok}
        expect.true(
            bool(failed & sound),
            f"Your tests all pass against a `money_weighted_return` that {fault}. No test notices.",
        )
