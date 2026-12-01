import numpy as np
from scipy import stats

from qcheck import CheckFailed, check, expect, short

CRISIS_C = np.array([
    [1.00, 0.92, 0.88, -0.50, 0.65, -0.20, 0.85],
    [0.92, 1.00, 0.80, -0.45, 0.60, -0.15, 0.80],
    [0.88, 0.80, 1.00, -0.35, 0.60, -0.10, 0.75],
    [-0.50, -0.45, -0.35, 1.00, 0.45, 0.35, -0.40],
    [0.65, 0.60, 0.60, 0.45, 1.00, 0.10, 0.55],
    [-0.20, -0.15, -0.10, 0.35, 0.10, 1.00, -0.15],
    [0.85, 0.80, 0.75, -0.40, 0.55, -0.15, 1.00],
])
CRISIS_VOLS = np.array([0.025, 0.024, 0.030, 0.006, 0.009, 0.015, 0.028])
BALANCED = np.array([0.30, 0.10, 0.05, 0.25, 0.15, 0.05, 0.10])
VALID_C = np.array([[1.0, 0.6, -0.3], [0.6, 1.0, -0.2], [-0.3, -0.2, 1.0]])
VALID_VOLS = np.array([0.012, 0.015, 0.005])


def reference_sigma(vols, C, floor=1e-6):
    values, V = np.linalg.eigh(C)
    if values[0] < floor:
        B = (V * np.maximum(values, floor)) @ V.T
        d = np.sqrt(np.diag(B))
        C = B / d[:, None] / d[None, :]
    return C * vols[:, None] * vols[None, :]


def covariance_of(s, vols, C, what):
    result = s.call("crisis_covariance", vols, C)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return a pair `(Sigma, repaired)`, but gave {short(result)}.")
    Sigma, repaired = result
    Sigma = np.asarray(Sigma, dtype=float)
    if Sigma.shape != C.shape:
        raise CheckFailed(f"The Sigma from `{what}` has shape {Sigma.shape}; it should be {C.shape}.")
    return Sigma, repaired


def quantile_se(p, n, sd):
    """Standard error of a sample quantile of n normal draws with standard deviation sd."""
    return float(np.sqrt(p * (1 - p) / n) / stats.norm.pdf(stats.norm.ppf(p)) * sd)


@check(
    "crisis_covariance: Ingrid's matrix is repaired, and the result can be simulated",
    concept="la.nearest_psd",
    feedback="Her matrix has a negative eigenvalue, so it must be repaired: clip at `floor`, rebuild, restore the "
    "unit diagonal, then scale by the volatilities on both sides, D C D. The result must be positive definite, "
    "which is what `np.linalg.cholesky` needs.",
)
def ingrid(s):
    Sigma, repaired = covariance_of(s, CRISIS_VOLS, CRISIS_C, "crisis_covariance(crisis_vols, crisis_C)")
    expect.equal(bool(repaired), True, what="the repaired flag for Ingrid's matrix")
    expected = reference_sigma(CRISIS_VOLS, CRISIS_C)
    bad = ~np.isclose(Sigma, expected, rtol=1e-9, atol=1e-14)
    if bad.any():
        i, j = (int(k) for k in np.argwhere(bad)[0])
        expect.close(float(Sigma[i, j]), float(expected[i, j]), kind="closed_form", what=f"Sigma[{i}, {j}]")
    try:
        np.linalg.cholesky(Sigma)
    except np.linalg.LinAlgError:
        raise CheckFailed("`np.linalg.cholesky` refuses the Sigma for Ingrid's matrix: it is not positive definite.")


@check(
    "crisis_covariance: a matrix that is already fine is used exactly as written",
    concept="la.positive_definite",
    feedback="Repair only when an eigenvalue is below `floor`. A positive definite matrix goes straight into D C D, "
    "untouched, and the flag says it was not repaired: Ingrid must be able to trust that her numbers were used.",
)
def valid_unchanged(s):
    Sigma, repaired = covariance_of(s, VALID_VOLS, VALID_C, "crisis_covariance(vols, a valid matrix)")
    expect.equal(bool(repaired), False, what="the repaired flag for a valid matrix")
    expected = VALID_C * np.outer(VALID_VOLS, VALID_VOLS)
    expect.true(np.allclose(Sigma, expected, rtol=1e-12, atol=0),
                "A valid matrix should give exactly C * np.outer(vols, vols), with nothing changed.")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.correlation_matrix",
    feedback="Ingrid keeps her hand-written matrix to compare with the repair. Build new arrays; never write into "
    "`C`, `vols` or `Sigma`.",
)
def untouched(s):
    s.expect_no_mutation("crisis_covariance", CRISIS_VOLS.copy(), CRISIS_C.copy())
    Sigma = reference_sigma(CRISIS_VOLS, CRISIS_C)
    before = Sigma.copy()
    s.fn("simulate_days")(Sigma, 10, np.random.default_rng(1))
    expect.true(np.array_equal(Sigma, before), "`simulate_days` changed the Sigma it was given.")


@check(
    "simulate_days: reproducible, nothing global, the right shape",
    concept="la.cholesky",
    feedback="Draw every shock from the `rng` you are given, so that a seed reproduces the crisis days exactly, and "
    "return one row per day and one column per asset class.",
)
def reproducible(s):
    Sigma = reference_sigma(CRISIS_VOLS, CRISIS_C)
    first = s.expect_reproducible("simulate_days", Sigma, 25)
    first = np.asarray(first, dtype=float)
    expect.true(first.shape == (25, 7), f"`simulate_days(Sigma, 25, rng)` should have shape (25, 7), not {first.shape}.")
    expect.true(not s.uses_global_random(within="simulate_days"),
                "`simulate_days` draws from NumPy's global random state; draw from `rng` instead.")


@check(
    "simulate_days: many simulated days have covariance Sigma and mean zero",
    category="numerical",
    concept="la.cholesky",
    feedback="Independent standard normal shocks Z, one row per day, become correlated returns as Z @ L.T, where "
    "L is the lower Cholesky factor of Sigma. Z @ L has covariance L'L instead, and adding anything to the shocks "
    "moves the mean away from zero.",
)
def covariance(s):
    Sigma = reference_sigma(CRISIS_VOLS, CRISIS_C)
    n = 40_000
    X = np.asarray(s.call("simulate_days", Sigma, n, rng=np.random.default_rng(20261203)), dtype=float)
    S = np.cov(X, rowvar=False)
    for j, k in [(0, 0), (0, 3), (3, 4), (4, 4), (0, 6)]:
        se = float(np.sqrt((Sigma[j, j] * Sigma[k, k] + Sigma[j, k] ** 2) / n))
        expect.estimate(S[j, k], float(Sigma[j, k]), se, what=f"the sample covariance [{j}, {k}] of {n} simulated days")
    expect.estimate(X[:, 0].mean(), 0.0, float(np.sqrt(Sigma[0, 0] / n)), what="the mean of the simulated global equity returns")


@check(
    "worst_day: the balanced portfolio's 1% worst day",
    category="numerical",
    concept="la.quadratic_forms",
    feedback="Simulate the days, combine them with the weights (one return per day), and take `np.quantile` at "
    "`level`. With normal shocks the answer sits near -2.33 times the portfolio's daily volatility, "
    "sqrt(w' Sigma w); a figure far from that means the simulation or the combination is wrong.",
)
def balanced(s):
    Sigma = reference_sigma(CRISIS_VOLS, CRISIS_C)
    n = 20_000
    sd = float(np.sqrt(BALANCED @ Sigma @ BALANCED))
    found = s.call("worst_day", BALANCED, Sigma, n, rng=np.random.default_rng(20261204))
    expect.estimate(found, sd * float(stats.norm.ppf(0.01)), quantile_se(0.01, n, sd),
                    what="worst_day(balanced, Sigma, 20000, rng)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.positive_definite",
    feedback="A hidden case is a valid matrix with two asset classes in perfect step: no negative eigenvalue, but "
    "one of zero. Such a matrix is positive semi-definite, not positive definite, and has no Cholesky factor. "
    "The floor exists to catch eigenvalues of zero as well as negative ones.",
)
def singular(s):
    C = np.ones((4, 4)) * 0.5
    np.fill_diagonal(C, 1.0)
    C[0, 1] = C[1, 0] = 1.0
    vols = np.array([0.02, 0.02, 0.01, 0.015])
    Sigma, repaired = covariance_of(s, vols, C, "crisis_covariance(...)")
    expect.equal(bool(repaired), True, what="the repaired flag")
    try:
        np.linalg.cholesky(Sigma)
    except np.linalg.LinAlgError:
        raise CheckFailed("The Sigma returned has no Cholesky factor.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.correlation_matrix",
    feedback="Hidden cases pass matrices that are not correlation matrices in form (not symmetric, a diagonal that "
    "is not ones, an entry above one), a volatility of zero, and a volatility vector of the wrong length. Each "
    "must be refused with ValueError before any eigenvalue is computed: a repair cannot fix a typing error.",
)
def malformed(s):
    fn = s.fn("crisis_covariance")
    asym = VALID_C.copy()
    asym[0, 1] = 0.7
    diag = VALID_C.copy()
    diag[2, 2] = 0.9
    above = VALID_C.copy()
    above[0, 1] = above[1, 0] = 1.2
    for vols, C in [(VALID_VOLS, asym), (VALID_VOLS, diag), (VALID_VOLS, above),
                    (np.array([0.012, 0.0, 0.005]), VALID_C), (np.array([0.012, 0.015]), VALID_C)]:
        expect.raises(ValueError, fn, vols.copy(), C.copy(), what="crisis_covariance(...)")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="la.cholesky",
    feedback="A hidden case uses another quantile level and a portfolio with a short position. The level must "
    "be passed to the quantile, and the weights used as given, signs included.",
)
def other_level(s):
    Sigma = reference_sigma(CRISIS_VOLS, CRISIS_C)
    w = np.array([0.6, 0.0, 0.0, 0.5, 0.0, 0.1, -0.2])
    n = 20_000
    sd = float(np.sqrt(w @ Sigma @ w))
    found = s.call("worst_day", w, Sigma, n, rng=np.random.default_rng(20261205), level=0.05)
    expect.estimate(found, sd * float(stats.norm.ppf(0.05)), quantile_se(0.05, n, sd), what="worst_day(...)")
