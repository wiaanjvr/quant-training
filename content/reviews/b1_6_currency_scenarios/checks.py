import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

VALUES = np.array([2_400_000.0, 1_900_000.0, 1_150_000.0])


def fx_sigma():
    with open("fx_rates.csv", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rate = {(row["date"], row["currency"]): float(row["usd_per_unit"]) for row in rows}
    dates = sorted({row["date"] for row in rows})
    P = np.array([[rate[(d, c)] for c in ("EUR", "GBP", "ZAR")] for d in dates])
    return np.cov(P[1:] / P[:-1] - 1, rowvar=False)


@check(
    "fx_scenarios: the three currencies move together as Sigma says",
    concept="la.cholesky",
    feedback="Multiply independent standard normal shocks, one row per day, by the transpose of the lower Cholesky "
    "factor: `Z @ L.T` has covariance L L' = Sigma. `Z @ L` has covariance L'L, which is a different matrix, and "
    "scaling each currency's shocks by its own volatility loses the correlations altogether.",
)
def covariance(s):
    Sigma = fx_sigma()
    n = 40_000
    X = s.call("fx_scenarios", Sigma, n, rng=np.random.default_rng(20261206))
    X = np.asarray(X, dtype=float) if X is not None else None
    if X is None or X.shape != (n, 3):
        raise CheckFailed(f"`fx_scenarios(Sigma, {n}, rng)` should have shape ({n}, 3), but gave {short(X)}.")
    S = np.cov(X, rowvar=False)
    for j in range(3):
        for k in range(j, 3):
            se = float(np.sqrt((Sigma[j, j] * Sigma[k, k] + Sigma[j, k] ** 2) / n))
            expect.estimate(S[j, k], float(Sigma[j, k]), se, what=f"the sample covariance [{j}, {k}] of the scenarios")


@check(
    "fx_scenarios: reproducible, and nothing drawn from global state",
    category="quality",
    concept="la.cholesky",
    feedback="Draw every shock from the `rng` you are given, so that Camille's scenarios can be produced again "
    "exactly from the seed.",
)
def reproducible(s):
    s.expect_reproducible("fx_scenarios", fx_sigma(), 20)
    expect.true(not s.uses_global_random(within="fx_scenarios"), "`fx_scenarios` draws from global random state.")


@check(
    "dollar_pnl: the family's one-day spread in dollars",
    category="numerical",
    concept="la.cholesky",
    feedback="Each scenario's dollar result is the three returns weighted by the dollar values: a matrix-vector "
    "product. Its standard deviation should be close to sqrt(v' Sigma v).",
)
def pnl(s):
    Sigma = fx_sigma()
    n = 20_000
    X = np.random.default_rng(20261207).standard_normal((n, 3)) @ np.linalg.cholesky(Sigma).T
    found = np.asarray(s.call("dollar_pnl", X, VALUES), dtype=float)
    expect.true(found.shape == (n,), f"`dollar_pnl(scenarios, values_usd)` should have shape ({n},), not {found.shape}.")
    expect.true(np.allclose(found, X @ VALUES, rtol=1e-12, atol=1e-6), "`dollar_pnl` should be `scenarios @ values_usd`.")
    sd = float(np.sqrt(VALUES @ Sigma @ VALUES))
    expect.estimate(found.std(ddof=1), sd, sd / np.sqrt(2 * n), what="the standard deviation of the dollar results")
