import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_x = _level.to_numpy()
RETURNS = _x[1:] / _x[:-1] - 1
MARCH = float(RETURNS[list(_level.index[1:]).index(pd.Timestamp("2024-03-12"))])


def normal_reference(r, threshold):
    """The standard normal cdf through math.erfc, with the sample standard deviation written out."""
    r = np.asarray(r, dtype=float)
    mean = r.sum() / len(r)
    sd = math.sqrt(((r - mean) ** 2).sum() / (len(r) - 1))
    z = (threshold - mean) / sd
    return 0.5 * math.erfc(-z / math.sqrt(2))


@check("The normal model gives the 12 March 2024 loss about 6.0e-6", concept="prob.pmf_pdf_cdf",
       feedback="Fit the normal with the mean and the sample standard deviation of the returns, then take its cdf at "
       "the threshold: the probability of that loss or worse.")
def normal_march(s):
    expect.close(s.call("normal_tail", RETURNS, MARCH), normal_reference(RETURNS, MARCH), kind="closed_form",
                 what="normal_tail(returns, THRESHOLD)")


@check("The sample standard deviation uses ddof=1", category="numerical", concept="prob.common_distributions",
       feedback="NumPy's `std` divides by n unless you pass `ddof=1`; the brief asks for the sample standard deviation, "
       "which divides by n - 1. On a short series the difference is large.")
def ddof(s):
    short = [0.01, -0.02, 0.03, 0.0]
    expect.close(s.call("normal_tail", short, -0.02), normal_reference(short, -0.02), kind="closed_form",
                 what="normal_tail([0.01, -0.02, 0.03, 0.0], -0.02)")


@check("At the mean, the normal model gives exactly one half", category="edge", concept="prob.pmf_pdf_cdf",
       feedback="A normal distribution is symmetric about its mean, so its cdf there is 0.5. If you get something "
       "else, the mean or the threshold is entering the cdf in the wrong place.")
def at_mean(s):
    expect.close(s.call("normal_tail", RETURNS, float(RETURNS.mean())), 0.5, kind="closed_form", what="normal_tail(returns, returns.mean())")


@check("The fitted Student t gives about 0.0021", concept="prob.fat_tails",
       feedback="`stats.t.fit(returns)` returns the degrees of freedom, the location and the scale, in that order; "
       "pass all three to `stats.t.cdf` after the threshold.")
def t_march(s):
    df, loc, scale = stats.t.fit(RETURNS)
    expect.close(s.call("t_tail", RETURNS, MARCH), float(stats.t.cdf(MARCH, df, loc, scale)), kind="numerical",
                 what="t_tail(returns, THRESHOLD)")


@check("The record: 3 days of 782, counting the day itself", concept="prob.random_variables",
       feedback="The empirical probability is the share of days at or below the threshold. The threshold is a day "
       "that happened, so 'at or below' must include it.")
def record(s):
    expect.close(s.call("empirical_tail", RETURNS, MARCH), 3 / 782, kind="closed_form", what="empirical_tail(returns, THRESHOLD)")
    expect.close(s.call("empirical_tail", [-0.05, -0.01, 0.02, -0.05], -0.05), 0.5, kind="closed_form",
                 what="empirical_tail([-0.05, -0.01, 0.02, -0.05], -0.05)")


@check("Return periods use 252 trading days", concept="prob.pmf_pdf_cdf",
       feedback="A day with probability p occurs 252 p times a year on average, so once every 1 / (252 p) years.")
def periods(s):
    p = normal_reference(RETURNS, MARCH)
    expect.close(s.call("return_period_years", p), 1 / (252 * p), kind="closed_form", what="return_period_years(normal probability)")
    expect.close(s.call("return_period_years", 0.0004), 1 / (252 * 0.0004), kind="closed_form", what="return_period_years(0.0004)")


@check("A probability of zero is never", category="edge", concept="prob.pmf_pdf_cdf",
       feedback="An event with probability 0 has no return period: it never happens. Check for zero before dividing "
       "and return `math.inf`.")
def never(s):
    expect.true(s.call("return_period_years", 0.0) == math.inf, "`return_period_years(0.0)` should be math.inf.")


@check("A list, an array and a Series give the same answers", category="edge", concept="ds.scipy_stats",
       feedback="Convert the input with `np.asarray(returns, dtype=float)` first. A pandas Series and a list do not "
       "behave like arrays in every respect: a list has no `.mean()`, and a Series' `.std()` already uses ddof=1.")
def inputs(s):
    series = pd.Series(RETURNS)
    for name in ("normal_tail", "empirical_tail"):
        a = s.call(name, RETURNS.tolist(), MARCH)
        b = s.call(name, series, MARCH)
        c = s.call(name, RETURNS, MARCH)
        expect.close(a, c, kind="closed_form", what=f"{name}(a list, THRESHOLD)")
        expect.close(b, c, kind="closed_form", what=f"{name}(a Series, THRESHOLD)")


@check("The returns and the fitted normal are drawn on one chart", category="quality", concept="ds.seaborn_distributions",
       feedback="Draw the returns with `sns.histplot(..., stat=\"density\")` and the normal's pdf with `ax.plot` on the "
       "same axes, at the top level of your file. A density histogram and a pdf share a vertical scale, so the "
       "tails can be compared by eye.")
def chart(s):
    axes = [ax for n in plt.get_fignums() for ax in plt.figure(n).axes]
    expect.true(any(ax.patches and ax.lines for ax in axes),
                "No axes hold both a histogram and a line. Draw the pdf on the same axes as the histogram.")
