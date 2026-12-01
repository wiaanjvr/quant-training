import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short

N = 50_000
Z = stats.norm.ppf(0.9)
# The top tenth of a standard normal has mean pdf(z) / 0.1. Its sample version averages the top k order statistics,
# whose cut-off is itself estimated, so its variance is Var((X - z)+) / (n 0.1^2), not the truncated variance / k.
TOP_MEAN = stats.norm.pdf(Z) / 0.1
_E1 = stats.norm.pdf(Z) - Z * 0.1
_E2 = (1 + Z**2) * 0.1 - Z * stats.norm.pdf(Z)
TAIL_VAR = (_E2 - _E1**2) / (0.1**2)


def result(s, n, te, seed):
    got = s.call("top_decile", n, te, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, tuple) and len(got) == 2,
                f"`top_decile({n}, {te}, rng)` should return a tuple of two averages, but it returned {short(got)}.")
    return got


@check("Year one: the top tenth look skilful", category="numerical", concept="stat.population_sample",
       feedback="Select the funds with the highest year-one active returns, the top int(n_funds * 0.1), and average "
       "their year-one returns. With no skill, that average is pure luck selected on.")
def year_one(s):
    got = result(s, N, 0.05, 20261221)
    expect.estimate(got[0], 0.05 * TOP_MEAN, 0.05 * math.sqrt(TAIL_VAR / N), what="top_decile(50000, 0.05, rng)[0]")


@check("Year two: the luck does not repeat", category="numerical", concept="stat.sampling_distribution",
       feedback="Year two's returns are drawn independently of year one's, so the selected funds' year-two average "
       "should be near zero. Use the same funds, chosen by year one, and their year-two column.")
def year_two(s):
    got = result(s, N, 0.05, 20261222)
    k = int(N * 0.1)
    expect.estimate(got[1], 0.0, 0.05 / math.sqrt(k), what="top_decile(50000, 0.05, rng)[1]")


@check("Every draw comes from rng", concept="stat.sampling_distribution",
       feedback="Draw from the `rng` argument only, so that a seed reproduces the list.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="top_decile"), "`top_decile` draws from global random state instead of `rng`.")
    s.expect_reproducible("top_decile", 1_000, 0.05)
