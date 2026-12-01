import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short

N_SAMPLES = 20_000
KEYS = {"sd_ratio", "skewness", "below_2se", "above_2se"}


def lottery_months(size, rng):
    return rng.exponential(0.02, size) - 0.02


def crash_months(size, rng):
    return np.where(rng.random(size) < 0.03, -0.15, 0.008)


CRASH = stats.rv_discrete(values=([-0.15, 0.008], [0.03, 0.97]))
C_MU, C_VAR, C_SKEW, C_KURT = (float(v) for v in CRASH.stats(moments="mvsk"))
C_SD = math.sqrt(C_VAR)


def lottery_tails(n):
    """The mean of n exponentials of scale 0.02 is Gamma(n, 0.02 / n); subtract 0.02 for the lottery."""
    g, se = stats.gamma(n, scale=0.02 / n), 0.02 / math.sqrt(n)
    return float(g.cdf(0.02 - 2 * se)), float(g.sf(0.02 + 2 * se))


def crash_below(n):
    """The crash average is 0.008 - 0.158 K / n with K ~ Binomial(n, 0.03): an exact tail."""
    cut = (0.008 - (C_MU - 2 * C_SD / math.sqrt(n))) * n / 0.158
    return float(stats.binom(n, 0.03).sf(math.ceil(cut) - 1))


def report(s, means, mu, sigma, n, what):
    got = s.call("clt_report", means, mu, sigma, n)
    expect.true(isinstance(got, dict) and set(got) == KEYS, f"`{what}` should be a dict with the keys {sorted(KEYS)}, but it is {short(got)}.")
    return got


def simulated(s, draw, n, seed):
    m = s.call("sample_means", draw, n, N_SAMPLES, np.random.default_rng(seed))
    expect.true(isinstance(m, np.ndarray) and m.shape == (N_SAMPLES,), f"`sample_means(draw, {n}, {N_SAMPLES}, rng)` should be an array of {N_SAMPLES} means, but it is {short(m)}.")
    return m


@check("The crash manager's mean, standard deviation and skewness", concept="prob.common_distributions",
       feedback="Weigh each of the two outcomes by its probability: the mean, then the squared and cubed deviations from "
       "it. Skewness divides the third central moment by the standard deviation cubed; with the rare outcome on the "
       "low side it is negative.")
def moments(s):
    got = s.call("two_point_moments", 0.03, -0.15, 0.008)
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`two_point_moments(0.03, -0.15, 0.008)` should be a tuple (mean, sd, skewness), but it is {short(got)}.")
    for value, want, name in zip(got, (C_MU, C_SD, C_SKEW), ("mean", "sd", "skewness")):
        expect.close(value, want, kind="closed_form", what=f"two_point_moments(0.03, -0.15, 0.008) {name}")
    other = stats.rv_discrete(values=([-0.4, 0.1], [0.2, 0.8])).stats(moments="mvsk")
    got = s.call("two_point_moments", 0.2, -0.4, 0.1)
    expect.close(got[2], float(other[2]), kind="closed_form", what="two_point_moments(0.2, -0.4, 0.1) skewness")


@check("sample_means: one (samples, n) draw, averaged by row", concept="prob.clt",
       feedback="Call `draw((samples, n), rng)` once and average along each row, so that every value is the mean of one "
       "sample of n months.")
def means(s):
    got = s.call("sample_means", crash_months, 36, 300, np.random.default_rng(20261202))
    want = crash_months((300, 36), np.random.default_rng(20261202)).mean(axis=1)
    expect.seq_close(list(np.asarray(got)), list(want), tol=1e-12, what="sample_means(crash_months, 36, 300, rng)")


@check("clt_report on a handful of averages", concept="prob.clt",
       feedback="Compute the standard error sigma / sqrt(n) once. The ratio divides the means' sample standard deviation "
       "(`ddof=1`) by it; the shares count the means at or beyond two standard errors from mu on each side.")
def handful(s):
    m = np.array([-0.012, -0.004, 0.0, 0.001, 0.003, 0.006, 0.015])
    got = report(s, m, 0.0, 0.03, 36, "clt_report(seven means, 0.0, 0.03, 36)")
    expect.close(got["sd_ratio"], float(np.std(m, ddof=1) / 0.005), kind="closed_form", what='clt_report(...)["sd_ratio"]')
    expect.close(got["skewness"], float(stats.skew(m)), kind="closed_form", what='clt_report(...)["skewness"]')
    expect.close(got["below_2se"], 1 / 7, kind="closed_form", what='clt_report(...)["below_2se"]')
    expect.close(got["above_2se"], 1 / 7, kind="closed_form", what='clt_report(...)["above_2se"]')


@check("A mean exactly on a band counts", category="edge", concept="prob.clt",
       feedback="The brief asks for the share at or below the lower band and at or above the upper one: use `<=` and "
       "`>=`, so that an average exactly two standard errors away is counted.")
def on_band(s):
    got = report(s, np.array([-0.5, 0.0, 0.0, 0.5]), 0.0, 0.5, 4, "clt_report([-0.5, 0, 0, 0.5], 0.0, 0.5, 4)")
    expect.close(got["below_2se"], 0.25, kind="closed_form", what='clt_report([-0.5, 0, 0, 0.5], 0.0, 0.5, 4)["below_2se"]')
    expect.close(got["above_2se"], 0.25, kind="closed_form", what='clt_report([-0.5, 0, 0, 0.5], 0.0, 0.5, 4)["above_2se"]')


@check("The lottery at 36 months: the right spread, lopsided tails", category="numerical", concept="prob.clt",
       feedback="The average of 36 lottery months is the mean of 36 exponentials, shifted: its spread is exactly "
       "sigma / sqrt(36), and its tails are still lopsided, about 1.3% below the lower band and 3.1% above the upper one. "
       "A different spread means the averages are not of 36 independent draws each.")
def lottery(s):
    m = simulated(s, lottery_months, 36, 20261203)
    got = report(s, m, 0.0, 0.02, 36, "clt_report(lottery means, 0.0, 0.02, 36)")
    below, above = lottery_tails(36)
    expect.estimate(got["below_2se"], below, math.sqrt(below * (1 - below) / N_SAMPLES), what='lottery "below_2se"')
    expect.estimate(got["above_2se"], above, math.sqrt(above * (1 - above) / N_SAMPLES), what='lottery "above_2se"')
    # sd of a sample standard deviation over its true value: 0.5 sqrt(2 / (N - 1) + excess kurtosis / N), where the
    # excess kurtosis of the mean of 36 exponentials is 6 / 36.
    expect.estimate(got["sd_ratio"], 1.0, 0.5 * math.sqrt(2 / (N_SAMPLES - 1) + (6 / 36) / N_SAMPLES), what='lottery "sd_ratio"')


@check("The crash manager at 36 months: no upper tail at all", category="numerical", concept="prob.clt_limits",
       feedback="The crash manager's average is 0.008 less 0.158 times the share of crash months, so it can never exceed "
       "0.008, which is below mu + 2 sigma / sqrt(36): the upper share is exactly 0. The lower share depends on how often "
       "four or more crashes fall in 36 months, about 2.2%.")
def crash(s):
    m = simulated(s, crash_months, 36, 20261204)
    got = report(s, m, C_MU, C_SD, 36, "clt_report(crash means, mu, sigma, 36)")
    expect.close(got["above_2se"], 0.0, tol=1e-15, what='crash "above_2se"')
    below = crash_below(36)
    expect.estimate(got["below_2se"], below, math.sqrt(below * (1 - below) / N_SAMPLES), what='crash "below_2se"')
    kurt_mean = C_KURT / 36
    expect.estimate(got["sd_ratio"], 1.0, 0.5 * math.sqrt(2 / (N_SAMPLES - 1) + kurt_mean / N_SAMPLES), what='crash "sd_ratio"')


@check("Hidden check", hidden=True, category="numerical", concept="prob.clt_limits",
       feedback="A hidden case averages the lottery over a very short record. The theorem's spread still holds while the "
       "shape is far from normal: one tail can be empty and the other much heavier than the normal's 2.28%. The method "
       "must be the same for any n.")
def four(s):
    m = simulated(s, lottery_months, 4, 20261205)
    got = report(s, m, 0.0, 0.02, 4, "four lottery months")
    below, above = lottery_tails(4)
    expect.close(got["below_2se"], below, tol=1e-12, what="four months, below")
    expect.estimate(got["above_2se"], above, math.sqrt(above * (1 - above) / N_SAMPLES), what="four months, above")


@check("Hidden check", hidden=True, category="quality", concept="prob.clt",
       feedback="A hidden case checks that `sample_means` draws only through the `draw` function and the `rng` it is "
       "given, so that a seed reproduces the averages and another seed changes them.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="sample_means"), "`sample_means` draws from global random state.")
    s.expect_reproducible("sample_means", lottery_months, 12, 100)
