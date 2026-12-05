import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short

# three funds: daily volatilities 1.2%, 0.5% and 0.9%; correlations 0.5, 0.6 and 0.3
COV = np.array([[1.44e-4, 3.0e-5, 6.48e-5], [3.0e-5, 2.5e-5, 1.35e-5], [6.48e-5, 1.35e-5, 8.1e-5]])
VALUES = np.array([4e6, 3e6, 2e6])


def draws(s, cov, horizon, n, seed, label):
    got = s.call("correlated_returns", cov, horizon, n, rng=np.random.default_rng(seed))
    got = np.asarray(got, dtype=float)
    expect.true(got.shape == (n, len(cov)), f"`correlated_returns({label})` should return an array of shape ({n}, {len(cov)}); "
                f"it returned shape {got.shape}.")
    return got


@check("The draws carry the covariance, scaled by the horizon", concept="risk.monte_carlo_var",
       feedback="Each row is one scenario: standard normal draws times the transposed Cholesky factor, times sqrt(horizon), "
       "so that the covariance of the rows is horizon x cov and their means are zero.")
def covariance(s):
    n, h = 200_000, 21
    x = draws(s, COV, h, n, 20261214, "cov, 21, 200_000, rng")
    target = h * COV
    sample = np.cov(x, rowvar=False)
    for i in range(3):
        expect.estimate(x[:, i].mean(), 0.0, math.sqrt(target[i, i] / n), what=f"the mean of column {i} of the draws")
        for j in range(i, 3):
            se = math.sqrt((target[i, i] * target[j, j] + target[i, j] ** 2) / n)
            what = f"the sample variance of column {i}" if i == j else f"the sample covariance of columns {i} and {j}"
            expect.estimate(sample[i, j], target[i, j], se, what=what)


@check("Reproducible, and drawn only from rng", category="quality", concept="ds.numpy_random",
       feedback="Draw every number from the rng you are given: the same seed must give the same scenarios and another seed "
       "different ones, and nothing may use np.random's global functions.")
def reproducible(s):
    s.expect_reproducible("correlated_returns", COV, 5, 1000)
    expect.true(not s.uses_global_random(), "Your code draws from numpy's global random state somewhere; draw from `rng`.")


@check("A matrix no returns could have", category="edge", concept="la.cholesky",
       feedback="Use the Cholesky factor: np.linalg.cholesky raises LinAlgError for a matrix that is not positive definite, "
       "and that error must reach the caller rather than being replaced by draws from a broken matrix.")
def not_pd(s):
    broken = np.array([[1e-4, 1.2e-4], [1.2e-4, 1e-4]])
    expect.raises(np.linalg.LinAlgError, s.fn("correlated_returns"), broken, 1, 100, np.random.default_rng(1),
                  what="correlated_returns(a matrix with a correlation of 1.2, 1, 100, rng)")


@check("The note's payoff, cliff included", concept="risk.monte_carlo_var",
       feedback="Coupon plus 1 at or above the barrier; coupon plus the ratio itself below it. A ratio exactly at the barrier "
       "is not a breach.")
def payoff(s):
    for ratio, expected in ((0.80, 1.09), (0.75, 1.09), (0.7499, 0.8399), (0.70, 0.79), (1.20, 1.09)):
        expect.close(s.call("note_payoff", ratio, 0.09, 0.75), expected, rel=1e-12, what=f"note_payoff({ratio}, 0.09, 0.75)")
    got = s.call("note_payoff", np.array([0.9, 0.8, 0.5]), 0.06, 0.8)
    expect.true(isinstance(got, np.ndarray), f"`note_payoff(array, 0.06, 0.8)` should return an array; it returned {short(got)}.")
    expect.seq_close(list(got), [1.06, 1.06, 0.56], tol=1e-12, what="note_payoff(np.array([0.9, 0.8, 0.5]), 0.06, 0.8)")


@check("Monte Carlo VaR converges to the parametric formula on a linear portfolio", concept="risk.parametric_var",
       feedback="Simulate the P&L as the draws times the values and take minus its (1 - confidence) quantile. On normal returns "
       "and linear holdings it must agree with z x sqrt(values' cov values) x sqrt(horizon), within sampling error.")
def converges(s):
    n = 100_000
    for confidence, horizon, seed in ((0.99, 21, 20261215), (0.95, 1, 20261216)):
        sd = math.sqrt(VALUES @ COV @ VALUES) * math.sqrt(horizon)
        truth = stats.norm.ppf(confidence) * sd
        a = 1 - confidence
        se = math.sqrt(a * (1 - a) / n) / (stats.norm.pdf(stats.norm.ppf(confidence)) / sd)
        got = s.call("linear_mc_var", VALUES, COV, horizon, confidence, n, rng=np.random.default_rng(seed))
        expect.estimate(got, truth, se, what=f"linear_mc_var(values, cov, {horizon}, {confidence}, {n:,}, rng)")


@check("A labelled covariance and a one-day horizon", category="edge", concept="la.cholesky",
       feedback="Accept the covariance as a DataFrame as well as an array; with a horizon of 1 the draws' covariance is the "
       "daily covariance itself.")
def dataframe(s):
    import pandas as pd

    frame = pd.DataFrame(COV, index=["MWEI", "SGBE", "KGLD"], columns=["MWEI", "SGBE", "KGLD"])
    n = 200_000
    x = draws(s, frame, 1, n, 20261217, "a labelled covariance, 1, 200_000, rng")
    sample = np.cov(x, rowvar=False)
    for i in range(3):
        se = math.sqrt(2 * COV[i, i] ** 2 / n)
        expect.estimate(sample[i, i], COV[i, i], se, what=f"the sample variance of column {i} with a horizon of 1")


@check("The VaR is reproducible from its seed", category="quality", concept="se.reproducibility",
       feedback="linear_mc_var must draw only from the rng it is given, through your own correlated_returns: one seed, one "
       "answer.")
def var_reproducible(s):
    s.expect_reproducible("linear_mc_var", VALUES, COV, 10, 0.99, 5000)
