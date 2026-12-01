import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

X = [0.031, -0.012, 0.044, 0.008, -0.021, 0.019, 0.027, 0.003, -0.006, 0.015]
Y = [0.002, -0.034, 0.011, -0.018, 0.029, -0.041, 0.006, -0.009, -0.025, 0.051, -0.013, -0.002, 0.018, -0.030]

_prices = pd.read_csv("fund_prices.csv", parse_dates=["date"])
_haef = _prices[_prices["fund_id"] == "HAEF"].set_index("date")["nav"].to_numpy()
_index = pd.read_csv("index.csv")["level"].to_numpy()
HAEF_ACTIVE = (_haef[1:] / _haef[:-1] - 1) - (_index[1:] / _index[:-1] - 1)


def pair(s, x, mu0, label):
    got = s.call("one_sample_t", x, mu0)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`one_sample_t({label})` should return a tuple (t, p), but it returned {short(got)}.")
    return got


def triple(s, x, y, label):
    got = s.call("welch_t", x, y)
    expect.true(isinstance(got, tuple) and len(got) == 3,
                f"`welch_t({label})` should return a tuple (t, df, p), but it returned {short(got)}.")
    return got


def one_ok(s, x, mu0, label):
    got, ref = pair(s, x, mu0, label), stats.ttest_1samp(np.asarray(x, dtype=float), mu0)
    expect.close(got[0], ref.statistic, kind="closed_form", what=f"one_sample_t({label})[0], the t statistic")
    expect.close(got[1], ref.pvalue, rel=1e-9, tol=0, what=f"one_sample_t({label})[1], the p-value")


def welch_ok(s, x, y, label):
    got, ref = triple(s, x, y, label), stats.ttest_ind(np.asarray(x, dtype=float), np.asarray(y, dtype=float), equal_var=False)
    expect.close(got[0], ref.statistic, kind="closed_form", what=f"welch_t({label})[0], the t statistic")
    expect.close(got[1], ref.df, kind="closed_form", what=f"welch_t({label})[1], the degrees of freedom")
    expect.close(got[2], ref.pvalue, rel=1e-9, tol=0, what=f"welch_t({label})[2], the p-value")


@check("One-sample t: statistic and two-sided p-value", concept="stat.t_tests",
       feedback="t is the sample mean minus mu0, divided by the standard error: the sample standard deviation (ddof=1) "
       "over the square root of n. The p-value counts both tails beyond |t| on n - 1 degrees of freedom.")
def one_sample(s):
    one_ok(s, X, 0.0, "x, 0.0")


@check("One-sample t against a non-zero null value", concept="stat.null_alternative",
       feedback="The null hypothesis says the mean is mu0, so the statistic measures the distance from mu0, not from zero.")
def nonzero(s):
    one_ok(s, X, 0.02, "x, 0.02")


@check("The p-value is two-sided", category="numerical", concept="stat.p_values",
       feedback="A two-sided p-value is P(|T| >= |t|): twice the upper tail beyond the absolute value of t. A sample "
       "whose mean is below mu0 must get the same p-value as its mirror image above it.")
def two_sided(s):
    t1, p1 = pair(s, X, 0.0, "x, 0.0")
    t2, p2 = pair(s, [-v for v in X], 0.0, "-x, 0.0")
    expect.close(t2, -t1, kind="closed_form", what="one_sample_t(-x)[0]")
    expect.close(p2, p1, kind="closed_form", what="one_sample_t(-x)[1]")
    expect.true(0 < p1 <= 1, f"A p-value must lie between 0 and 1; `one_sample_t(x, 0.0)` gave {p1}.")


@check("Welch: statistic, degrees of freedom and p-value", concept="stat.t_tests",
       feedback="Each group contributes its own squared standard error, var(ddof=1) / n. t divides the difference of "
       "means by the square root of their sum, and the Welch-Satterthwaite formula gives the degrees of freedom.")
def welch(s):
    welch_ok(s, X, Y, "x, y")


@check("Welch with a small, volatile group", category="edge", concept="stat.t_tests",
       feedback="When the groups have different sizes and spreads, the degrees of freedom fall well below n_x + n_y - 2. "
       "Use each group's own variance; never pool them.")
def unequal(s):
    small = [0.12, -0.31, 0.44, -0.09]
    welch_ok(s, small, X, "four volatile values, x")


@check("A very strong effect: a tiny p-value, not zero", category="numerical", concept="stat.p_values",
       feedback="1 - cdf(t) rounds to zero once it is below about 1e-16. `stats.t.sf(t, df)` computes the tail area "
       "directly and keeps its precision.")
def tiny(s):
    strong = list(np.linspace(0.010, 0.012, 40))
    one_ok(s, strong, 0.0, "40 returns near 0.011, 0.0")


@check("Lists, arrays and Series are accepted, and none is changed", category="quality", concept="ds.scipy_stats",
       feedback="Convert inputs with `np.asarray(x, dtype=float)` and compute from the copies; do not centre or sort the "
       "caller's data in place.")
def inputs(s):
    welch_ok(s, pd.Series(X), np.array(Y), "pd.Series(x), np.array(y)")
    s.expect_no_mutation("one_sample_t", pd.Series(X), 0.0)
    s.expect_no_mutation("welch_t", pd.Series(X), pd.Series(Y))


@check("Halberd's daily active return", concept="stat.t_tests",
       feedback="Subtract the index's daily return from HAEF's each day and test whether the mean is zero.")
def halberd(s):
    one_ok(s, HAEF_ACTIVE, 0.0, "haef_active, 0.0")
