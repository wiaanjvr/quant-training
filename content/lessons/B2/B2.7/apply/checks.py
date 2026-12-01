import csv
import math
from decimal import Decimal, getcontext

import numpy as np

from qcheck import check, expect, short

TICKERS = ["BWS", "TMH", "ALD", "HLD", "SBT", "ABE"]
RAW = np.arange(2021, 2026, dtype=float)


def eigen_exact(x):
    """The Hessian's two eigenvalues in 50-digit decimal arithmetic, from its trace and determinant."""
    getcontext().prec = 50
    xs = [Decimal(repr(float(v))) for v in x]
    n = Decimal(len(xs))
    m1, m2 = sum(xs) / n, sum(v * v for v in xs) / n
    trace, det = 2 * (1 + m2), 4 * (m2 - m1 * m1)
    root = (trace * trace - 4 * det).sqrt()
    return float(2 * det / (trace + root)), float((trace + root) / 2)


def ls_slope(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return float(((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum())


def revenue(ticker):
    with open("fundamentals.csv", encoding="utf-8", newline="") as handle:
        rows = sorted((r for r in csv.DictReader(handle) if r["ticker"] == ticker), key=lambda r: r["fiscal_year"])
    return np.array([float(r["fiscal_year"]) for r in rows]), np.array([float(r["revenue_m"]) for r in rows])


def growth_case(s, years, values, what):
    got = s.call("fit_growth", years.copy(), values.copy())
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`{what}` should return (growth, steps), but it returned {short(got)}.")
    growth, steps = got
    want = math.exp(ls_slope(years, np.log(values))) - 1
    expect.close(float(growth), want, kind="numerical", what=f"{what}[0]")
    expect.true(isinstance(steps, (int, np.integer)) and 1 <= steps <= 1000,
                f"`{what}[1]` is {short(steps)}: the descent should report the steps it took, at most 1,000.")


@check(
    "fit_hessian: constant, and set by the inputs alone",
    concept="calc.gradient",
    feedback="Differentiate the gradient (2 mean(r), 2 mean(r x)) once more in a and b: the result is 2 times "
    "[[1, mean x], [mean x, mean of x squared]], whatever y and the parameters are.",
)
def hessian(s):
    for x in (RAW, RAW - RAW.mean(), np.array([0.5, 1.5, 4.0])):
        want = 2 * np.array([[1.0, x.mean()], [x.mean(), (x**2).mean()]])
        got = s.call("fit_hessian", x.copy())
        expect.true(isinstance(got, np.ndarray) and got.shape == (2, 2), f"`fit_hessian` should return a 2 x 2 array, but it returned {short(got)}.")
        for index in np.ndindex(2, 2):
            expect.close(float(got[index]), float(want[index]), kind="closed_form", what=f"fit_hessian({x.tolist()}){list(index)}")


@check(
    "stable_rate: 2 over the largest eigenvalue",
    concept="calc.learning_rate",
    feedback="On a quadratic, a step multiplies the error along each eigenvector by 1 - rate x eigenvalue, which must stay "
    "between -1 and 1 for every eigenvalue: the rate must be below 2 over the largest. For the raw years it is about 2.4e-7.",
)
def stable(s):
    for x in (RAW, RAW - RAW.mean(), np.array([0.5, 1.5, 4.0])):
        expect.close(s.call("stable_rate", x.copy()), 2 / eigen_exact(x)[1], kind="numerical", what=f"stable_rate({x.tolist()})")


@check(
    "condition_number and the two constants",
    concept="calc.learning_rate",
    feedback="The condition number is the largest eigenvalue over the smallest. Raw years near 2023 give about 8.4e12: the "
    "intercept and the slope trade off almost perfectly. Centred, the Hessian is diagonal with eigenvalues 2 and 4.",
)
def condition(s):
    low, high = eigen_exact(RAW)
    expect.close(s.var("RAW_CONDITION"), high / low, rel=1e-2, what="RAW_CONDITION")
    expect.close(s.var("CENTRED_CONDITION"), 2.0, kind="numerical", what="CENTRED_CONDITION")
    x = np.array([0.5, 1.5, 4.0])
    low, high = eigen_exact(x)
    expect.close(s.call("condition_number", x.copy()), high / low, kind="numerical", what="condition_number([0.5, 1.5, 4.0])")


@check(
    "fit_growth: Brightwater Software, as least squares has it",
    concept="calc.gradient_descent",
    feedback="Fit log revenue on rescaled years by gradient descent until the gradient is tiny, then turn the slope back "
    "into years and the growth into exp(b) - 1. Brightwater's is about 9.8% a year, and the descent should report "
    "how many steps it took.",
)
def brightwater(s):
    years, values = revenue("BWS")
    growth_case(s, years, values, "fit_growth(BWS years, BWS revenue)")


@check(
    "GROWTH: six companies",
    concept="calc.exp_log",
    feedback="One fit per ticker, on its five fiscal years in order. The slope of log revenue is the continuously "
    "compounded growth; exp(slope) - 1 is the annual rate. Sable Therapeutics' revenue barely moved: a growth near zero is right.",
)
def growth_table(s):
    found = s.var("GROWTH")
    expect.true(isinstance(found, dict) and sorted(found) == sorted(TICKERS), f"`GROWTH` should be a dict with the keys {TICKERS}, but it is {short(found)}.")
    for ticker in TICKERS:
        years, values = revenue(ticker)
        expect.close(float(found[ticker]), math.exp(ls_slope(years, np.log(values))) - 1, kind="numerical", what=f"GROWTH['{ticker}']")


@check(
    "fit_growth changes nothing it is given",
    category="quality",
    concept="ds.numpy_vectorisation",
    feedback="Build new arrays for the rescaled years and the log revenue; do not write into the caller's arrays.",
)
def untouched(s):
    years, values = revenue("TMH")
    s.expect_no_mutation("fit_growth", years, values)


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="calc.learning_rate",
    feedback="A hidden case fits thirty years of history. Centring alone leaves the slope direction far steeper than the "
    "intercept direction when the years are spread widely; rescaling them to unit spread as well makes the curvature "
    "the same in every direction, so a fixed rate converges quickly whatever the span.",
)
def long_history(s):
    rng = np.random.default_rng(20261201)
    years = np.arange(1996, 2026, dtype=float)
    values = 250.0 * np.exp(0.04 * (years - 1996) + rng.normal(0, 0.05, len(years)))
    growth_case(s, years, values, "fit_growth(a thirty-year history)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.debugging",
    feedback="A hidden case fits quarterly observations, forty of them at fractional years, of a company whose revenue is "
    "shrinking. The fit must not assume whole years, five points or growth, and the result can be negative.",
)
def quarterly(s):
    years = 2016 + np.arange(40) / 4
    values = 80.0 * np.exp(-0.06 * (years - 2016)) * (1 + 0.02 * np.cos(np.arange(40) * 1.7))
    growth_case(s, years, values, "fit_growth(forty quarters of a shrinking company)")
