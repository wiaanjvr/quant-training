import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

N = 20_000
KEYS = {"mean", "naive_se", "ar1_se", "naive_ratio", "ar1_ratio"}


def normal_months(size, rng):
    return rng.normal(0.003, 0.02, size)


def smoothed_months(size, rng):
    phi = 0.4
    x = rng.normal(0.0, 0.02, size)
    for t in range(1, size[-1]):
        x[..., t] = phi * x[..., t - 1] + np.sqrt(1 - phi**2) * x[..., t]
    return 0.003 + x


def venture_multiples(size, rng):
    return 1 + rng.pareto(1.5, size)


# The share of honest bars. For independent normal months it is exact: |mean - mu| <= 1.96 s / sqrt(n) exactly when
# a t statistic with n - 1 degrees of freedom is within 1.96 of 0. For the other two there is no closed form; each
# reference comes from 4,000,000 simulated records (seeds 11, 12 and 13, in the author's notes), and its own
# standard error is added to the check's.
def t_share(n):
    return float(2 * stats.t(n - 1).cdf(1.96) - 1)


REFERENCE = {("smoothed", 36): (0.7869495, 0.000205), ("venture", 36): (0.658308, 0.000237),
             ("venture", 12): (0.5956388, 0.000245), ("smoothed", 12): (0.762817, 0.000213)}


def record():
    r = pd.read_csv("oriel_record.csv")
    return (r["fund_return"] - r["benchmark_return"]).to_numpy()


def ref_ar1(x):
    """Naive standard error, and the lag-one correlation as Pearson's r between x[1:] and x[:-1]."""
    x = [float(v) for v in x]
    n = len(x)
    m = sum(x) / n
    naive = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1)) / math.sqrt(n)
    a, b = x[1:], x[:-1]
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    rho = sum((p - ma) * (q - mb) for p, q in zip(a, b)) / math.sqrt(sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b))
    return m, naive, naive * math.sqrt((1 + rho) / (1 - rho))


def share(s, draw, n, seed, mu, samples=N):
    got = s.call("honest_share", draw, n, samples, mu, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, (float, np.floating)) and 0 <= got <= 1, f"`honest_share(...)` should be a share between 0 and 1, but it is {short(got)}.")
    return float(got)


@check("honest_share: each row a record, its own standard error, one draw", concept="prob.standard_error",
       feedback="Make one call `draw((samples, n), rng)`. For each row take the mean and the standard error "
       "`std(ddof=1) / sqrt(n)` along `axis=1`, then the share of rows with `abs(mean - mu) <= 1.96 * se`.")
def mechanics(s):
    got = share(s, normal_months, 36, 20261202, 0.003, samples=500)
    x = normal_months((500, 36), np.random.default_rng(20261202))
    want = float((np.abs(x.mean(axis=1) - 0.003) <= 1.96 * x.std(axis=1, ddof=1) / 6).mean())
    expect.close(got, want, kind="closed_form", what="honest_share(normal_months, 36, 500, 0.003, rng)")


@check("Independent normal months: about 94% of bars are honest", category="numerical", concept="prob.clt",
       feedback="With independent months and a finite variance the bar should hold about 94% of the time at 36 months "
       "(95% less a small-sample effect). Far less means the standard error is computed across the wrong axis, or "
       "with the wrong n.")
def normal(s):
    want = t_share(36)
    expect.estimate(share(s, normal_months, 36, 20261203, 0.003), want, math.sqrt(want * (1 - want) / N), what="honest_share(normal_months, 36, 20_000, 0.003, rng)")


@check("Smoothed months: the bar is honest only about 79% of the time", category="numerical", concept="prob.clt_limits",
       feedback="Positively correlated months scatter their average more widely than sigma / sqrt(n) says, so the usual "
       "bar is too narrow. The share should be well below 95%, about 79%, with the standard error taken from each "
       "record's own months.")
def smoothed(s):
    want, ref_se = REFERENCE[("smoothed", 36)]
    expect.estimate(share(s, smoothed_months, 36, 20261204, 0.003), want, math.sqrt(want * (1 - want) / N + ref_se**2),
                    what="honest_share(smoothed_months, 36, 20_000, 0.003, rng)")


@check("ar1_standard_error on Oriel's record", concept="prob.clt_limits",
       feedback="Multiply the usual standard error by sqrt((1 + rho) / (1 - rho)), with rho the correlation of each "
       "month with the previous one as `pd.Series(x).autocorr()` computes it.")
def oriel(s):
    _, _, want = ref_ar1(record())
    expect.close(s.call("ar1_standard_error", record()), want, kind="closed_form", what="ar1_standard_error(excess)")


@check("A negative correlation narrows the bar", category="edge", concept="prob.clt_limits",
       feedback="When each month tends to reverse the last, rho is negative and (1 + rho) / (1 - rho) is below 1: the "
       "average is more precise than the usual formula says. The same expression covers both directions.")
def reversing(s):
    x = [0.02, -0.01, 0.015, -0.012, 0.018, -0.008, 0.011, -0.015, 0.02, -0.005]
    _, naive, want = ref_ar1(x)
    got = s.call("ar1_standard_error", x)
    expect.close(got, want, kind="closed_form", what="ar1_standard_error(alternating months)")
    expect.true(got < naive, "With alternating months the dependence-adjusted standard error should be smaller than the usual one.")


@check("record_summary for Oriel: 1.39 standard errors, and 0.93", concept="prob.standard_error",
       feedback="Report the mean, the usual standard error, the adjusted one, and the mean divided by each. The ratio "
       "is how many standard errors the average sits from zero.")
def summary(s):
    m, naive, adjusted = ref_ar1(record())
    got = s.call("record_summary", record())
    expect.true(isinstance(got, dict) and set(got) == KEYS, f"`record_summary(excess)` should be a dict with the keys {sorted(KEYS)}, but it is {short(got)}.")
    for key, want in (("mean", m), ("naive_se", naive), ("ar1_se", adjusted), ("naive_ratio", m / naive), ("ar1_ratio", m / adjusted)):
        expect.close(got[key], want, kind="closed_form", what=f'record_summary(excess)["{key}"]')


@check("Hidden check", hidden=True, category="numerical", concept="prob.clt_limits",
       feedback="A hidden case uses the heavy-tailed venture multiples. With infinite variance, a record's own standard "
       "deviation usually understates the spread, and only about two bars in three are honest; the method must be the "
       "same for any draw and any true mean.")
def venture(s):
    want, ref_se = REFERENCE[("venture", 36)]
    expect.estimate(share(s, venture_multiples, 36, 20261205, 3.0), want, math.sqrt(want * (1 - want) / N + ref_se**2), what="venture multiples")


@check("Hidden check", hidden=True, category="numerical", concept="prob.clt",
       feedback="A hidden case uses shorter records. The share must use the n it is given, for the standard error and "
       "for each record's length.")
def twelve(s):
    want = t_share(12)
    expect.estimate(share(s, normal_months, 12, 20261206, 0.003), want, math.sqrt(want * (1 - want) / N), what="12 normal months")
    want, ref_se = REFERENCE[("smoothed", 12)]
    expect.estimate(share(s, smoothed_months, 12, 20261207, 0.003), want, math.sqrt(want * (1 - want) / N + ref_se**2), what="12 smoothed months")


@check("Hidden check", hidden=True, category="quality", concept="prob.standard_error",
       feedback="A hidden case checks that `honest_share` draws only through `draw` and the `rng` it is given, and that "
       "the summaries leave the series they are given unchanged.")
def hygiene(s):
    expect.true(not s.uses_global_random(within="honest_share"), "`honest_share` draws from global random state.")
    s.expect_reproducible("honest_share", normal_months, 36, 200, mu=0.003)
    s.expect_no_mutation("record_summary", pd.Series(record()))
    s.expect_no_mutation("ar1_standard_error", list(record()))
