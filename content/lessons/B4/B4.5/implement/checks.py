import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short

EDGE, SD = 0.02 / 12, 0.04 / math.sqrt(12)
TRIALS = 20_000


def approx_reference(edge, sd, n, alpha):
    """Phi written with math.erf, independent of scipy's normal."""
    phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))  # noqa: E731
    z = stats.norm.ppf(1 - alpha / 2)
    d = edge * math.sqrt(n) / sd
    return phi(d - z) + phi(-d - z)


def exact_power(edge, sd, n, alpha):
    """The t-test's exact power from the noncentral t distribution."""
    df, nc = n - 1, edge * math.sqrt(n) / sd
    c = stats.t.ppf(1 - alpha / 2, df)
    return float(stats.nct.sf(c, df, nc) + stats.nct.cdf(-c, df, nc))


def months_reference(annual_edge, te, target, alpha):
    n = 2
    while approx_reference(annual_edge / 12, te / math.sqrt(12), n, alpha) < target:
        n += 1
    return n


def simulated(s, edge, sd, n, alpha, seed, label):
    got = s.call("simulated_power", edge, sd, n, alpha, TRIALS, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, (float, np.floating)) and 0 <= got <= 1,
                f"`simulated_power({label})` should return a share between 0 and 1, but it returned {short(got)}.")
    return float(got)


@check("approx_power: 36 months of a 2% edge with 4% tracking error", concept="stat.power",
       feedback="The statistic is centred on edge x sqrt(n) / sd. The power is the normal probability beyond the critical "
       "value on the upper side plus the probability beyond minus the critical value on the lower side.")
def approx(s):
    for n, alpha in [(36, 0.05), (120, 0.05), (36, 0.10)]:
        expect.close(s.call("approx_power", EDGE, SD, n, alpha), approx_reference(EDGE, SD, n, alpha), kind="closed_form",
                     what=f"approx_power(edge, sd, {n}, {alpha})")


@check("With no edge the power is alpha, and the sign of the edge does not matter", category="edge", concept="stat.power",
       feedback="When the null is true, the probability of rejecting is the type I error rate, alpha. A two-sided test "
       "detects an edge of -x exactly as often as one of +x, so include both tails.")
def no_edge(s):
    expect.close(s.call("approx_power", 0.0, SD, 36, 0.05), 0.05, kind="closed_form", what="approx_power(0.0, sd, 36, 0.05)")
    expect.close(s.call("approx_power", -EDGE, SD, 36, 0.05), approx_reference(EDGE, SD, 36, 0.05), kind="closed_form",
                 what="approx_power(-edge, sd, 36, 0.05)")


@check("simulated_power agrees with the t-test's exact power", category="numerical", concept="stat.power",
       feedback="Simulate a (trials, n) array of normal observations with the given mean and standard deviation, run a "
       "two-sided one-sample t-test on each row, and return the share rejected at alpha.")
def simulated_36(s):
    truth = exact_power(EDGE, SD, 36, 0.05)
    expect.estimate(simulated(s, EDGE, SD, 36, 0.05, 20261251, "edge, sd, 36, 0.05, 20000, rng"), truth,
                    math.sqrt(truth * (1 - truth) / TRIALS), what="simulated_power(edge, sd, 36, 0.05, 20000, rng)")


@check("Simulated with no edge: the test rejects alpha of the time", category="numerical", concept="stat.type_errors",
       feedback="With a true mean of zero, the share of rejections is the false-positive rate, which a correct t-test holds "
       "at alpha. Test each row against zero, two-sided, and use the `alpha` you are given.")
def simulated_null(s):
    expect.estimate(simulated(s, 0.0, SD, 12, 0.10, 20261252, "0.0, sd, 12, 0.10, 20000, rng"), 0.10,
                    math.sqrt(0.10 * 0.90 / TRIALS), what="simulated_power(0.0, sd, 12, 0.10, 20000, rng)")


@check("Every draw comes from rng, and a seed reproduces the result", concept="prob.simulation",
       feedback="Draw from the `rng` argument only, as one (trials, n) array.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulated_power"), "`simulated_power` draws from global random state instead of `rng`.")
    s.expect_reproducible("simulated_power", EDGE, SD, 36, 0.05, 500)


@check("months_needed: 377 months for a 2% edge with 4% tracking error", concept="stat.power",
       feedback="Convert to monthly figures (edge / 12, tracking error / sqrt(12)) and count n upwards from 2 until the "
       "approximate power reaches the target.")
def months(s):
    expect.equal(s.call("months_needed", 0.02, 0.04), months_reference(0.02, 0.04, 0.8, 0.05), what="months_needed(0.02, 0.04)")


@check("months_needed for other targets, levels and edges", concept="stat.power",
       feedback="Pass `target` and `alpha` through to the power calculation. Halving the edge roughly quadruples the "
       "months needed.")
def months_other(s):
    for args in [(0.04, 0.04, 0.8, 0.05), (0.02, 0.04, 0.9, 0.05), (0.03, 0.06, 0.8, 0.01)]:
        expect.equal(s.call("months_needed", *args), months_reference(*args), what=f"months_needed{args}")


@check("An edge so large that two months suffice", category="edge", concept="stat.power",
       feedback="Start counting at two months and test that value itself before moving on.")
def tiny_n(s):
    expect.equal(s.call("months_needed", 1.2, 0.04), months_reference(1.2, 0.04, 0.8, 0.05), what="months_needed(1.2, 0.04)")
