import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short


def exact_se(t, n):
    """With the shift equal to t, the weighted indicator's second moment is exp(t^2) P(Z > 2t)."""
    p = stats.norm.sf(t)
    return math.sqrt((math.exp(t * t) * stats.norm.sf(2 * t) - p * p) / n)


def call(s, t, n, seed):
    got = s.call("tail_beyond", t, n, np.random.default_rng(seed))
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`tail_beyond({t}, {n}, rng)` should return (estimate, se), but it returned {short(got)}.")
    return float(got[0]), float(got[1])


@check("4.5 standard deviations", concept="stat.importance_sampling",
       feedback="Draw from N(threshold, 1), keep the draws beyond the threshold, and weight each by "
       "exp(-threshold z + threshold^2 / 2), the ratio of the two densities.")
def far(s):
    est, se = call(s, 4.5, 100_000, 20262301)
    want = exact_se(4.5, 100_000)
    expect.estimate(est, stats.norm.sf(4.5), want, what="tail_beyond(4.5, 100_000, rng)[0]")
    expect.close(se, want, rel=0.05, what="tail_beyond(4.5, 100_000, rng)[1]")


@check("Another threshold", category="edge", concept="stat.importance_sampling",
       feedback="Use the threshold you are given for both the shift and the cut-off.")
def another(s):
    est, se = call(s, 2.0, 100_000, 20262302)
    want = exact_se(2.0, 100_000)
    expect.estimate(est, stats.norm.sf(2.0), want, what="tail_beyond(2.0, 100_000, rng)[0]")
    expect.close(se, want, rel=0.05, what="tail_beyond(2.0, 100_000, rng)[1]")


@check("Draws come from rng", category="quality", concept="se.reproducibility",
       feedback="Draw from the `rng` you are given so that a seed reproduces the estimate.")
def rng_only(s):
    expect.true(not s.uses_global_random(within="tail_beyond"), "`tail_beyond` draws from global random state.")
    s.expect_reproducible("tail_beyond", 3.0, 1000)
