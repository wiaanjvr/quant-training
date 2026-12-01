import ast
import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
BANNED = {"cholesky", "cho_factor"}
WIDGET = np.array([[2.25, 0.72], [0.72, 0.64]])      # sigma1 1.5, sigma2 0.8, rho 0.6, as in the widget
IMPOSSIBLE = np.array([[1.0, 0.9, 0.9], [0.9, 1.0, -0.5], [0.9, -0.5, 1.0]])
# Ingrid's stitched correlation matrix for MWEI, MWEF, HAEF, SGBE and KGLD, to four decimals.
INGRID = np.array([
    [1.0, 0.9997, 0.9731, -0.4538, -0.1531],
    [0.9997, 1.0, 0.9491, -0.5566, -0.0138],
    [0.9731, 0.9491, 1.0, -0.4544, -0.1425],
    [-0.4538, -0.5566, -0.4544, 1.0, 0.0678],
    [-0.1531, -0.0138, -0.1425, 0.0678, 1.0],
])


def fund_sigma():
    """Daily sample covariance of five funds' NAV returns, read with csv only. MWEI and MWEF are near-copies."""
    if "sigma" not in _CACHE:
        funds = ["MWEI", "MWEF", "HAEF", "SGBE", "KGLD"]
        with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row["fund_id"] in funds]
        nav = {(row["date"], row["fund_id"]): float(row["nav"]) for row in rows}
        dates = sorted({row["date"] for row in rows})
        P = np.array([[nav[(d, f)] for f in funds] for d in dates])
        X = P[1:] / P[:-1] - 1
        D = X - X.mean(axis=0)
        _CACHE["sigma"] = D.T @ D / (len(X) - 1)
    return _CACHE["sigma"].copy()


def factor(s, A, what):
    L = s.call("cholesky", A)
    if not isinstance(L, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(L)}.")
    if L.shape != A.shape:
        raise CheckFailed(f"`{what}` has shape {L.shape}; it should have the shape of A, {A.shape}.")
    return L


def expect_factor(s, A, what):
    L = factor(s, A, what)
    expected = np.linalg.cholesky(A)
    scale = float(np.abs(expected).max())
    bad = ~np.isclose(L, expected, rtol=1e-9, atol=1e-9 * scale)
    if bad.any():
        i, j = (int(k) for k in np.argwhere(bad)[0])
        raise CheckFailed(f"`{what}[{i}, {j}]` is {L[i, j]:.10g}, but the Cholesky factor has {expected[i, j]:.10g} there.")
    return L


@check(
    "cholesky: the widget's covariance matrix",
    concept="la.cholesky",
    feedback="Work column by column: L[j, j] is the square root of A[j, j] minus the squares already in row j, and "
    "each L[i, j] below it is (A[i, j] minus the cross sum of rows i and j so far) divided by L[j, j]. NumPy's "
    "factor is the lower-triangular one, with the zeros above the diagonal.",
)
def widget(s):
    expect_factor(s, WIDGET, "cholesky(np.array([[2.25, 0.72], [0.72, 0.64]]))")


@check(
    "cholesky: five funds, two of them near-copies",
    category="numerical",
    concept="la.cholesky",
    feedback="Every entry of L must be computed from A and the entries of L already found, in the right order. "
    "MWEI and MWEF are nearly the same fund, so the second diagonal entry is tiny: an error in the order of the "
    "sums shows up there first.",
)
def near_copies(s):
    A = fund_sigma()
    L = expect_factor(s, A, "cholesky(Sigma of MWEI, MWEF, HAEF, SGBE and KGLD)")
    residual = float(np.abs(L @ L.T - A).max())
    expect.true(residual <= 1e-12 * float(np.abs(A).max()), f"`L @ L.T` differs from `A` by {residual:.3g}.")


@check(
    "cholesky: lower-triangular, with a positive diagonal, for any size",
    concept="la.cholesky",
    feedback="Everything above the diagonal of L is zero, and every diagonal entry is a positive square root. "
    "Start from `np.zeros((n, n))` and fill only the entries on and below the diagonal. For a 1 by 1 matrix the "
    "factor is the volatility, and for uncorrelated assets the square roots of the variances: your loops must "
    "handle a column with no earlier columns and an empty cross sum.",
)
def triangular(s):
    expect_factor(s, np.array([[0.0004]]), "cholesky(np.array([[0.0004]]))")
    expect_factor(s, np.diag([0.0004, 0.0001, 0.0009]), "cholesky(np.diag([0.0004, 0.0001, 0.0009]))")
    rng = np.random.default_rng(20261201)
    M = rng.standard_normal((6, 4))
    A = M.T @ M / 5 + 0.1 * np.eye(4)
    L = expect_factor(s, A, "cholesky(a 4 by 4 covariance matrix)")
    expect.true(np.all(np.triu(L, 1) == 0), "`cholesky` put non-zero entries above the diagonal.")
    expect.true(np.all(np.diag(L) > 0), "`cholesky` gave a diagonal entry that is not positive.")


@check(
    "cholesky refuses a matrix that is not positive definite, Ingrid's included",
    category="edge",
    concept="la.positive_definite",
    feedback="When the quantity under a square root is zero or negative, the matrix is not positive definite and "
    "has no Cholesky factor: raise `ValueError` rather than taking the square root of a negative number or "
    "dividing by zero. A matrix that is not symmetric has no Cholesky factor either.",
)
def refuses(s):
    fn = s.fn("cholesky")
    expect.raises(ValueError, fn, IMPOSSIBLE.copy(), what="cholesky(np.array([[1, 0.9, 0.9], [0.9, 1, -0.5], [0.9, -0.5, 1]]))")
    expect.raises(ValueError, fn, INGRID.copy(), what="cholesky(Ingrid's stitched correlation matrix)")
    expect.raises(ValueError, fn, np.array([[1.0, 0.5], [0.2, 1.0]]), what="cholesky(np.array([[1.0, 0.5], [0.2, 1.0]]))")


@check(
    "cholesky leaves its argument unchanged",
    category="quality",
    concept="la.cholesky",
    feedback="Build L in a new array. Writing into `A` would quietly change the covariance matrix the caller goes on "
    "to use.",
)
def untouched(s):
    s.expect_no_mutation("cholesky", fund_sigma())


@check(
    "is_positive_semidefinite: valid, singular and impossible matrices",
    concept="la.positive_definite",
    feedback="Judge by the eigenvalues: positive semi-definite means none is below zero, allowing `tol` for "
    "rounding. A matrix of two identical assets is singular but perfectly valid; a matrix with a clearly negative "
    "eigenvalue is not, however reasonable its entries look. A positive determinant proves nothing: two negative "
    "eigenvalues multiply to a positive number.",
)
def semidefinite(s):
    two_trios = np.zeros((6, 6))
    two_trios[:3, :3] = IMPOSSIBLE
    two_trios[3:, 3:] = IMPOSSIBLE
    cases = [
        (fund_sigma(), True, "the five funds' covariance matrix"),
        (np.array([[0.04, 0.04], [0.04, 0.04]]), True, "np.array([[0.04, 0.04], [0.04, 0.04]])"),
        (IMPOSSIBLE.copy(), False, "np.array([[1, 0.9, 0.9], [0.9, 1, -0.5], [0.9, -0.5, 1]])"),
        (INGRID.copy(), False, "Ingrid's stitched matrix"),
        (two_trios, False, "two impossible trios side by side, whose determinant is positive"),
    ]
    for A, expected, label in cases:
        found = s.call("is_positive_semidefinite", A)
        expect.true(isinstance(found, (bool, np.bool_)), f"`is_positive_semidefinite({label})` should give True or False, not {short(found)}.")
        expect.equal(bool(found), expected, what=f"is_positive_semidefinite({label})")


@check(
    "is_positive_semidefinite allows for rounding, and rejects an unsymmetric matrix",
    category="edge",
    concept="la.symmetric_eigen",
    feedback="A valid matrix that has been through floating-point arithmetic can have a smallest eigenvalue of "
    "-1e-13 instead of 0: compare with `-tol`, not with zero. And a matrix that is not symmetric is not a "
    "covariance matrix at all.",
)
def rounding(s):
    v = np.array([1.0, -1.0]) / np.sqrt(2)
    nearly = np.array([[0.04, 0.04], [0.04, 0.04]]) - 1e-13 * np.outer(v, v)
    expect.equal(bool(s.call("is_positive_semidefinite", nearly)), True, what="is_positive_semidefinite(a valid matrix with eigenvalue -1e-13)")
    expect.equal(bool(s.call("is_positive_semidefinite", np.array([[1.0, 0.5], [0.2, 1.0]]))), False,
                 what="is_positive_semidefinite(np.array([[1.0, 0.5], [0.2, 1.0]]))")


@check(
    "simulate_returns: Z @ L.T, with Z drawn in one call from rng",
    concept="la.cholesky",
    feedback="Draw every shock at once as `rng.standard_normal((T, n))`, one row per day, and multiply by the "
    "transpose of the Cholesky factor: each row z becomes L z, whose covariance is L L' = Sigma.",
)
def recipe(s):
    Sigma = fund_sigma()
    found = s.call("simulate_returns", Sigma, 300, rng=np.random.default_rng(20261201))
    found = np.asarray(found, dtype=float) if found is not None else None
    if found is None or found.shape != (300, 5):
        raise CheckFailed(f"`simulate_returns(Sigma, 300, rng)` should have shape (300, 5), but gave {short(found)}.")
    expected = np.random.default_rng(20261201).standard_normal((300, 5)) @ np.linalg.cholesky(Sigma).T
    expect.true(np.allclose(found, expected, rtol=1e-9, atol=1e-15),
                "The simulated days differ from `Z @ L.T` with `Z = rng.standard_normal((T, n))` drawn in one call.")


@check(
    "simulate_returns: reproducible, nothing global, and the right covariance",
    category="numerical",
    concept="la.cholesky",
    feedback="Use only the generator you are given, so that a seed reproduces the scenarios exactly. If the sample "
    "covariance of many simulated days is far from Sigma, check the multiplication: `Z @ L` gives covariance "
    "L'L, not LL'.",
)
def covariance(s):
    Sigma = np.array([[0.0004, 0.00012, -0.00003], [0.00012, 0.000225, 0.0], [-0.00003, 0.0, 0.0001]])
    s.expect_reproducible("simulate_returns", Sigma, 50)
    expect.true(not s.uses_global_random(within="simulate_returns"),
                "`simulate_returns` draws from NumPy's global random state; draw from `rng` instead.")
    T = 40_000
    X = np.asarray(s.call("simulate_returns", Sigma, T, rng=np.random.default_rng(20261202)), dtype=float)
    S = np.cov(X, rowvar=False)
    for j in range(3):
        for k in range(j, 3):
            se = float(np.sqrt((Sigma[j, j] * Sigma[k, k] + Sigma[j, k] ** 2) / T))
            expect.estimate(S[j, k], float(Sigma[j, k]), se, what=f"the sample covariance [{j}, {k}] of {T} simulated days")


@check(
    "Built by hand: no library Cholesky inside cholesky",
    category="quality",
    concept="la.cholesky",
    feedback="`np.linalg.cholesky`, `scipy.linalg.cholesky` and `cho_factor` are what the checks use to judge your "
    "factor. The point is to compute it from the formulas, one column at a time.",
)
def by_hand(s):
    node = s.function_node("cholesky")
    if node is None:
        raise CheckFailed("I could not find a function called `cholesky`.")
    found = {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)} & BANNED
    found |= {n.func.id for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)} & {"cho_factor"}
    expect.true(not found, f"`cholesky` calls {', '.join(sorted(found))}.")
