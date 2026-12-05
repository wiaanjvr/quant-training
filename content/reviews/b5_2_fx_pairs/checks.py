import math

import numpy as np

from qcheck import check, expect


def moments(s, v1, v2, rho, n, seed, label):
    got = np.asarray(s.call("correlated_pairs", v1, v2, rho, n, np.random.default_rng(seed)), dtype=float)
    expect.true(got.shape == (n, 2), f"`correlated_pairs({label})` should have shape ({n}, 2), but has {got.shape}.")
    expect.estimate(got[:, 0].std(ddof=1), v1, v1 / math.sqrt(2 * (n - 1)), what=f"the first column's standard deviation ({label})")
    expect.estimate(got[:, 1].std(ddof=1), v2, v2 / math.sqrt(2 * (n - 1)), what=f"the second column's standard deviation ({label})")
    expect.estimate(np.corrcoef(got.T)[0, 1], rho, (1 - rho**2) / math.sqrt(n), what=f"the sample correlation ({label})")


@check("Sterling and the euro", concept="stat.correlated_sampling",
       feedback="Build the 2 by 2 covariance from the volatilities and the correlation, factor it with "
       "`np.linalg.cholesky`, and multiply standard normal rows by the transposed factor.")
def gbp_eur(s):
    moments(s, 0.005, 0.0046, 0.6, 200_000, 20262303, "0.005, 0.0046, 0.6")


@check("A negative correlation", category="edge", concept="stat.correlated_sampling",
       feedback="Nothing in the construction assumes a positive correlation: the factor's off-diagonal entry simply "
       "turns negative.")
def negative(s):
    moments(s, 0.009, 0.003, -0.4, 200_000, 20262304, "0.009, 0.003, -0.4")


@check("Draws come from rng", category="quality", concept="se.reproducibility",
       feedback="Draw from the `rng` you are given so that a seed reproduces the data.")
def rng_only(s):
    expect.true(not s.uses_global_random(within="correlated_pairs"), "`correlated_pairs` draws from global random state.")
    s.expect_reproducible("correlated_pairs", 0.005, 0.0046, 0.6, 100)
