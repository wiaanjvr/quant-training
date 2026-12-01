import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short


def record():
    return pd.read_csv("oriel_record.csv")


def ref_excess():
    rows = list(record().itertuples())
    return [r.fund_return - r.benchmark_return for r in rows], [r.month for r in rows]


EX, MONTHS = ref_excess()


def ref_se(x):
    m = sum(x) / len(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1)) / math.sqrt(len(x))


def normal_sf(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


@check("excess_returns: fund less benchmark, indexed by month", concept="prob.standard_error",
       feedback="Subtract the benchmark's return from the fund's for each month, and index the result by the `month` "
       "column so that every figure can be traced to its month.")
def excess(s):
    got = s.call("excess_returns", record())
    expect.true(isinstance(got, pd.Series) and len(got) == 36, f"`excess_returns(record)` should be a Series of 36 months, but it is {short(got)}.")
    expect.equal([str(i) for i in got.index[[0, -1]]], ["2023-11", "2026-10"], what="excess_returns(record).index[[0, -1]]")
    expect.seq_close(list(got.to_numpy()), EX, tol=1e-12, what="excess_returns(record)")


@check("Oriel's standard error is 0.00293", concept="prob.standard_error",
       feedback="Divide the sample standard deviation (`ddof=1`) by the square root of the number of months. Dividing by "
       "n itself treats the average as 36 times more precise than one month instead of 6 times.")
def oriel_se(s):
    expect.close(s.call("standard_error", EX), ref_se(EX), kind="closed_form", what="standard_error(excess)")
    expect.close(s.call("standard_error", [0.01, 0.03, -0.01, 0.05]), ref_se([0.01, 0.03, -0.01, 0.05]), kind="closed_form",
                 what="standard_error([0.01, 0.03, -0.01, 0.05])")


@check("The normal approximation to the average", concept="prob.clt",
       feedback="The average of n independent months is approximately normal with mean mu and standard deviation "
       "sigma / sqrt(n). Standardise the threshold with that standard deviation, not with sigma, and take the upper tail.")
def clt_prob(s):
    m, sd = sum(EX) / 36, ref_se(EX) * 6
    expect.close(s.call("prob_mean_at_least", m, 0.0, sd, 36), normal_sf(m / (sd / 6)), kind="closed_form",
                 what="prob_mean_at_least(average, 0.0, sd, 36)")
    expect.close(s.call("prob_mean_at_least", 0.004, 0.0, 0.024, 36), normal_sf(1.0), kind="closed_form",
                 what="prob_mean_at_least(0.004, 0.0, 0.024, 36)")


@check("At the mean the probability is one half, and longer records are less forgiving", category="edge", concept="prob.clt",
       feedback="A normal distribution is symmetric about its mean, so a threshold equal to mu has probability 0.5. A "
       "threshold above mu becomes less likely as n grows, because the standard error shrinks.")
def symmetric(s):
    expect.close(s.call("prob_mean_at_least", 0.002, 0.002, 0.03, 50), 0.5, kind="closed_form", what="prob_mean_at_least(0.002, 0.002, 0.03, 50)")
    short_run = s.call("prob_mean_at_least", 0.005, 0.0, 0.02, 12)
    long_run = s.call("prob_mean_at_least", 0.005, 0.0, 0.02, 120)
    expect.true(long_run < short_run, f"`prob_mean_at_least(0.005, 0.0, 0.02, n)` should fall as n grows, but it gave {short_run:.4f} at 12 months and {long_run:.4f} at 120.")


@check("Months needed: the smallest record that puts the edge k standard errors from zero", concept="prob.standard_error",
       feedback="Solve k sigma / sqrt(n) <= mu for n: n >= (k sigma / mu)^2, rounded up to a whole month. The answer must "
       "meet the condition, and one month fewer must not.")
def needed(s):
    for mu, sigma, k in ((sum(EX) / 36, ref_se(EX) * 6, 2), (0.002, 0.03, 2), (0.01, 0.045, 3)):
        n = s.call("months_needed", mu, sigma, k)
        expect.true(isinstance(n, (int, np.integer)), f"`months_needed({mu:.5f}, {sigma:.5f}, {k})` should be a whole number, but it is {short(n)}.")
        ok = k * sigma / math.sqrt(n) <= mu and (n == 1 or k * sigma / math.sqrt(n - 1) > mu)
        expect.true(ok, f"`months_needed({mu:.5f}, {sigma:.5f}, {k})` gave {n}; that is not the smallest record that puts the edge {k} standard errors from zero.")
    expect.raises(ValueError, s.fn("months_needed"), 0.0, 0.02, 2, what="months_needed(0.0, 0.02, 2)")


@check("sample_means: one draw of shape (samples, n), averaged by row", concept="prob.clt",
       feedback="Call `draw((samples, n), rng)` once and take the mean along each row (`axis=1`), so that each of the "
       "`samples` values is the average of one sample of n draws.")
def means_shape(s):
    draw = lambda size, rng: rng.normal(0.003, 0.02, size)
    got = s.call("sample_means", draw, 36, 500, np.random.default_rng(20261202))
    expect.true(isinstance(got, np.ndarray) and got.shape == (500,), f"`sample_means(draw, 36, 500, rng)` should be an array of 500 means, but it is {short(got)}.")
    want = np.random.default_rng(20261202).normal(0.003, 0.02, (500, 36)).mean(axis=1)
    expect.seq_close(list(got), list(want), tol=1e-12, what="sample_means(draw, 36, 500, rng)")
    s.expect_reproducible("sample_means", draw, 36, 50)


@check("Averages of 36 skewed draws scatter by sigma / sqrt(36)", category="numerical", concept="prob.clt",
       feedback="The mean of n independent draws has mean mu and standard deviation sigma / sqrt(n) whatever the parent. "
       "If the spread of your means is sigma or sigma / n, the average is taken along the wrong axis or over the wrong "
       "number of draws.")
def scatter(s):
    draw = lambda size, rng: rng.exponential(1.0, size)
    got = s.call("sample_means", draw, 36, 20_000, np.random.default_rng(20261203))
    sd_m, kurt_m, big_n = 1 / 6, 6 / 36, 20_000
    expect.estimate(float(np.mean(got)), 1.0, sd_m / math.sqrt(big_n), what="sample_means(exponential, 36, 20_000, rng).mean()")
    # sd of the sample standard deviation: sigma / 2 * sqrt(2 / (N - 1) + excess kurtosis / N); the mean of 36
    # exponentials is Gamma(36), whose excess kurtosis is 6 / 36.
    expect.estimate(float(np.std(got, ddof=1)), sd_m, sd_m / 2 * math.sqrt(2 / (big_n - 1) + kurt_m / big_n),
                    what="sample_means(exponential, 36, 20_000, rng).std(ddof=1)")
