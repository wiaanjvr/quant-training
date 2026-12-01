import math

import numpy as np
import pandas as pd
from scipy import integrate

from qcheck import check, expect, short

_r = pd.read_csv("kittiwake_record.csv")
_a = (_r["fund_return"] - _r["benchmark_return"]).to_numpy()
KITTI_X, KITTI_S = _a.mean() * 12, _a.std(ddof=1) * math.sqrt(12)


def gain_form(m0, tau, x, s):
    """The update written as a correction to the prior: m0 + K (x - m0), K = tau^2 / (tau^2 + s^2)."""
    k = tau**2 / (tau**2 + s**2)
    return m0 + k * (x - m0), math.sqrt((1 - k) * tau**2)


def beta_cdf(x, c, d):
    """By numerical integration of the density written out with log-gamma functions."""
    log_norm = math.lgamma(c + d) - math.lgamma(c) - math.lgamma(d)
    value, _ = integrate.quad(lambda u: math.exp(log_norm + (c - 1) * math.log(u) + (d - 1) * math.log1p(-u)), 0, x)
    return value


def normal_cdf(x, m, sd):
    return 0.5 * math.erfc(-(x - m) / (sd * math.sqrt(2)))


def pair(s, name, args, label):
    got = s.call(name, *args)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`{name}({label})` should return a tuple of two numbers, but it returned {short(got)}.")
    return float(got[0]), float(got[1])


@check("normal_posterior agrees with the gain form of the update", concept="stat.conjugate_updating",
       feedback="Add the precisions (one over each variance); the posterior mean is the precision-weighted average of the "
       "prior mean and the estimate, and the posterior standard deviation is one over the square root of the total precision.")
def normal_basic(s):
    for args in ((0.0, 0.02, 0.06, 0.04), (0.01, 0.03, -0.02, 0.015), (0.0, 0.02, KITTI_X, KITTI_S)):
        got, want = pair(s, "normal_posterior", args, ", ".join(f"{a:.4g}" for a in args)), gain_form(*args)
        expect.close(got[0], want[0], kind="closed_form", what=f"normal_posterior{args}[0]")
        expect.close(got[1], want[1], kind="closed_form", what=f"normal_posterior{args}[1]")


@check("Vague and confident priors", category="edge", concept="stat.prior_posterior",
       feedback="A prior with an enormous standard deviation carries almost no information, so the posterior is the data's "
       "estimate and standard error; a prior far more precise than the data barely moves.")
def extremes(s):
    vague = pair(s, "normal_posterior", (0.0, 1e4, 0.07, 0.03), "0, 1e4, 0.07, 0.03")
    expect.close(vague[0], 0.07, rel=1e-6, what="normal_posterior(0, 1e4, 0.07, 0.03)[0]")
    expect.close(vague[1], 0.03, rel=1e-6, what="normal_posterior(0, 1e4, 0.07, 0.03)[1]")
    firm = pair(s, "normal_posterior", (0.01, 1e-5, 0.20, 0.05), "0.01, 1e-5, 0.20, 0.05")
    expect.close(firm[0], 0.01, rel=1e-6, what="normal_posterior(0.01, 1e-5, 0.20, 0.05)[0]")


@check("Prior and data play symmetric roles", category="edge", concept="stat.prior_posterior",
       feedback="Swapping the prior with the estimate, mean for mean and standard deviation for standard error, gives the "
       "same posterior: both are pieces of normal evidence about the same quantity.")
def symmetric(s):
    a = pair(s, "normal_posterior", (0.01, 0.02, 0.05, 0.03), "0.01, 0.02, 0.05, 0.03")
    b = pair(s, "normal_posterior", (0.05, 0.03, 0.01, 0.02), "0.05, 0.03, 0.01, 0.02")
    expect.close(a[0], b[0], kind="closed_form", what="normal_posterior with the roles swapped")


@check("beta_posterior", concept="stat.conjugate_updating",
       feedback="Successes add to the first parameter and failures (trials minus successes) to the second; no trials, no change.")
def beta_basic(s):
    expect.equal(tuple(s.call("beta_posterior", 10, 10, 11, 12)), (21, 11), what="beta_posterior(10, 10, 11, 12)")
    expect.equal(tuple(s.call("beta_posterior", 2, 3, 0, 0)), (2, 3), what="beta_posterior(2, 3, 0, 0)")
    expect.equal(tuple(s.call("beta_posterior", 1, 1, 0, 9)), (1, 10), what="beta_posterior(1, 1, 0, 9)")


@check("normal_credible: the tails hold the right probability", concept="stat.credible_intervals",
       feedback="Take the normal quantiles at (1 - level) / 2 and (1 + level) / 2 with the posterior's mean and standard "
       "deviation; each tail then holds half of 1 - level.")
def normal_interval(s):
    for mean, sd, level in ((0.0142, 0.0192, 0.95), (0.02, 0.01, 0.90)):
        low, high = pair(s, "normal_credible", (mean, sd, level), f"{mean}, {sd}, {level}")
        expect.close(normal_cdf(low, mean, sd), (1 - level) / 2, tol=1e-9, what=f"the probability below normal_credible({mean}, {sd}, {level})[0]")
        expect.close(normal_cdf(high, mean, sd), (1 + level) / 2, tol=1e-9, what=f"the probability below normal_credible({mean}, {sd}, {level})[1]")
    low, _ = pair(s, "normal_credible", (0.0, 1.0), "0, 1")
    expect.close(low, -1.959963984540054, kind="numerical", what="normal_credible(0, 1)[0] (level defaults to 0.95)")


@check("beta_credible: the tails hold the right probability", concept="stat.credible_intervals",
       feedback="Take the Beta(c, d) quantiles at (1 - level) / 2 and (1 + level) / 2 (`stats.beta.ppf`). The interval is "
       "not symmetric about the mean when c and d differ.")
def beta_interval(s):
    for c, d, level in ((21, 11, 0.95), (3, 15, 0.90)):
        low, high = pair(s, "beta_credible", (c, d, level), f"{c}, {d}, {level}")
        expect.close(beta_cdf(low, c, d), (1 - level) / 2, tol=1e-7, what=f"the probability below beta_credible({c}, {d}, {level})[0]")
        expect.close(beta_cdf(high, c, d), (1 + level) / 2, tol=1e-7, what=f"the probability below beta_credible({c}, {d}, {level})[1]")


@check("Kittiwake's posterior", concept="stat.prior_posterior",
       feedback="The estimate is the mean monthly active return times 12; its standard error the tracking error (monthly "
       "standard deviation, ddof=1, times sqrt(12)) over the square root of one year. Under N(0, 0.02^2) the posterior "
       "mean is about 0.0142.")
def kittiwake(s):
    got = pair(s, "normal_posterior", (0.0, 0.02, KITTI_X, KITTI_S), "0, 0.02, kittiwake's estimate, its standard error")
    want = gain_form(0.0, 0.02, KITTI_X, KITTI_S)
    expect.close(got[0], want[0], kind="closed_form", what="kittiwake's posterior mean")
    expect.true("0.014" in s.stdout or "1.4" in s.stdout, "Print Kittiwake's posterior mean (about 0.0142, or 1.42%) as the brief asks.")
