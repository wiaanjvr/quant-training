import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_x = pd.read_csv("index.csv")["level"].to_numpy()
R = _x[1:] / _x[:-1] - 1
MARCH = -0.04554971828841181
MEAN, SD = R.mean(), R.std(ddof=1)
P_NORMAL = 0.5 * math.erfc(-((MARCH - MEAN) / SD) / math.sqrt(2))
DF, LOC, SCALE = stats.t.fit(R)
P_T = float(stats.t.cdf(MARCH, DF, LOC, SCALE))


def binomial_upper(k, p, n):
    """P(K >= k) by adding the upper terms directly, so that tiny tails keep their digits."""
    return sum(math.comb(n, j) * p**j * (1 - p) ** (n - j) for j in range(k, n + 1))


def poisson_upper(k, rate):
    return 1 - sum(math.exp(-rate) * rate**j / math.factorial(j) for j in range(k))


@check("Three or more such days in 782: under the normal and under the t", concept="prob.common_distributions",
       feedback="The number of days is a binomial count. P(K >= 3) is its upper tail; `1 - cdf(3)` leaves out K = 3, "
       "and for a probability as small as the normal's the subtraction also loses most of its digits.")
def binomial(s):
    expect.close(s.call("prob_at_least", 3, P_NORMAL, 782), binomial_upper(3, P_NORMAL, 782), tol=1e-15, rel=1e-6,
                 what="prob_at_least(3, p_normal, 782)")
    expect.close(s.call("prob_at_least", 3, P_T, 782), binomial_upper(3, P_T, 782), kind="closed_form",
                 what="prob_at_least(3, p_t, 782)")


@check("At least zero is certain; a probability of zero gives nothing", category="edge", concept="prob.pmf_pdf_cdf",
       feedback="Every count is at least 0, so P(K >= 0) = 1. If each day has probability 0, no day can count.")
def edges(s):
    expect.close(s.call("prob_at_least", 0, 0.3, 10), 1.0, kind="closed_form", what="prob_at_least(0, 0.3, 10)")
    expect.close(s.call("prob_at_least", 1, 0.0, 10), 0.0, kind="closed_form", what="prob_at_least(1, 0.0, 10)")
    expect.close(s.call("prob_at_least", 10, 0.5, 10), 0.5**10, kind="closed_form", what="prob_at_least(10, 0.5, 10)")


@check("The Poisson tail, and its agreement with the binomial for rare days", concept="prob.common_distributions",
       feedback="A Poisson count with mean `rate` has P(N = j) = e^(-rate) rate^j / j!. With rate = days times p and p "
       "small it is close to the binomial.")
def poisson(s):
    rate = 782 * P_T
    got = s.call("poisson_at_least", 3, rate)
    expect.close(got, poisson_upper(3, rate), kind="closed_form", what="poisson_at_least(3, 782 * p_t)")
    expect.close(got, binomial_upper(3, P_T, 782), rel=0.002, what="poisson_at_least against the binomial")


@check("1% and 0.1% quantiles under the three models", concept="prob.pmf_pdf_cdf",
       feedback="A quantile is the inverse of the cdf: `ppf(q)` of the fitted distribution. Use the sample standard "
       "deviation for the normal and all three of `stats.t.fit`'s results for the t.")
def quantiles(s):
    for q in (0.01, 0.001):
        expect.close(s.call("loss_quantile", R, q, "normal"), float(MEAN + SD * stats.norm.ppf(q)), kind="closed_form",
                     what=f'loss_quantile(returns, {q}, "normal")')
        expect.close(s.call("loss_quantile", R, q, "t"), float(LOC + SCALE * stats.t.ppf(q, DF)), kind="numerical",
                     what=f'loss_quantile(returns, {q}, "t")')
        expect.close(s.call("loss_quantile", R, q, "empirical"), float(np.quantile(R, q)), kind="closed_form",
                     what=f'loss_quantile(returns, {q}, "empirical")')


@check("Fat tails show far out: the t's 0.1% loss is much larger than the normal's", category="numerical",
       concept="prob.fat_tails",
       feedback="Compare the two models' 0.1% quantiles: the t's should be far more negative. If they are close, the "
       "t is probably being used without its location and scale.")
def fat(s):
    normal = s.call("loss_quantile", R, 0.001, "normal")
    t = s.call("loss_quantile", R, 0.001, "t")
    expect.true(t < normal - 0.015, f"The t's 0.1% quantile ({t:.4f}) should be well below the normal's ({normal:.4f}).")


@check("An unknown model raises ValueError", category="edge", concept="ds.scipy_stats",
       feedback="Only 'normal', 't' and 'empirical' are models; anything else, including a typing slip, should raise "
       "ValueError rather than fall through to one of them.")
def unknown(s):
    expect.raises(ValueError, s.fn("loss_quantile"), R, 0.01, "lognormal", what='loss_quantile(returns, 0.01, "lognormal")')
    expect.raises(ValueError, s.fn("loss_quantile"), R, 0.01, "Normal", what='loss_quantile(returns, 0.01, "Normal")')


@check("The z-score rule: observed against expected", concept="prob.fat_tails",
       feedback="Standardise each return with the sample mean and standard deviation, count those more than z from "
       "zero in either direction, and compare with the number of days times P(|Z| > z) for a standard normal, which "
       "is two tails.")
def outliers(s):
    for z in (3, 4):
        got = s.call("outlier_excess", R, z)
        expect.true(isinstance(got, tuple) and len(got) == 2, f"`outlier_excess(returns, {z})` should be a tuple, but it is {short(got)}.")
        scores = (R - MEAN) / SD
        expect.equal(int(got[0]), int((np.abs(scores) > z).sum()), what=f"outlier_excess(returns, {z})[0]")
        expect.close(got[1], len(R) * math.erfc(z / math.sqrt(2)), kind="closed_form", what=f"outlier_excess(returns, {z})[1]")
