import ast
import csv

import numpy as np
import scipy.linalg

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
BANNED = {"qr", "lstsq", "solve", "inv", "pinv", "svd", "solve_triangular"}
# Naledi's exposure matrix: one row per exposure, one column per approved fund.
PLANNING = np.array([
    [0.10, 0.20, 0.25, 0.00, 0.07, 0.00],
    [0.15, 0.35, 0.60, 0.00, 0.90, 0.00],
    [0.35, 0.25, 0.04, 0.50, 0.00, 0.00],
    [0.20, 0.15, 0.08, 0.42, 0.00, 0.00],
    [0.00, 0.00, 0.00, 0.00, 0.00, 1.20],
    [0.20, 0.05, 0.03, 0.08, 0.03, -0.20],
])


def regression():
    """Tobias's regression, read with csv only: X = [1, MWEI, SGBE] (782, 3) and y = HAEF's returns."""
    if "X" not in _CACHE:
        funds = ["MWEI", "SGBE", "HAEF"]
        with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row["fund_id"] in funds]
        nav = {(row["date"], row["fund_id"]): float(row["nav"]) for row in rows}
        dates = sorted({row["date"] for row in rows})
        P = np.array([[nav[(d, f)] for f in funds] for d in dates])
        Rt = P[1:] / P[:-1] - 1
        _CACHE["X"] = np.column_stack([np.ones(len(Rt)), Rt[:, 0], Rt[:, 1]])
        _CACHE["y"] = Rt[:, 2]
    return _CACHE["X"].copy(), _CACHE["y"].copy()


def factors(s, A, what):
    result = s.call("gram_schmidt", A)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return a pair `(Q, R)`, but gave {short(result)}.")
    Q, R = (np.asarray(x, dtype=float) for x in result)
    T, k = A.shape
    if Q.shape != (T, k) or R.shape != (k, k):
        raise CheckFailed(f"`{what}` gave Q of shape {Q.shape} and R of shape {R.shape}; they should be {(T, k)} and {(k, k)}.")
    return Q, R


def expect_qr(s, A, what):
    Q, R = factors(s, A, what)
    k = A.shape[1]
    gap = float(np.abs(Q.T @ Q - np.eye(k)).max())
    expect.true(gap < 1e-10, f"The columns of Q from `{what}` are not orthonormal: Q'Q differs from the identity by {gap:.3g}.")
    expect.true(np.all(np.tril(R, -1) == 0), f"R from `{what}` has non-zero entries below the diagonal.")
    expect.true(np.all(np.diag(R) > 0), f"R from `{what}` has a diagonal entry that is not positive: {np.diag(R)}.")
    gap = float(np.abs(Q @ R - A).max())
    expect.true(gap <= 1e-12 * max(1.0, float(np.abs(A).max())), f"`Q @ R` differs from A by {gap:.3g}.")
    reference = np.linalg.qr(A)[1]
    reference = reference * np.sign(np.diag(reference))[:, None]       # NumPy's rows, signed to a positive diagonal
    expect.true(np.allclose(R, reference, rtol=1e-8, atol=1e-12),
                f"R from `{what}` differs from the QR factor with a positive diagonal.")
    return Q, R


@check(
    "gram_schmidt: Tobias's regression matrix",
    concept="la.lu_qr",
    feedback="For each column, subtract its projections onto the columns of Q found so far, recording each dot "
    "product in R above the diagonal; the length of what is left is the diagonal entry, and dividing by it gives "
    "the next column of Q. The product Q @ R must give back A.",
)
def regression_qr(s):
    X, y = regression()
    expect_qr(s, X, "gram_schmidt(X)")


@check(
    "gram_schmidt: a square matrix, Naledi's six funds",
    concept="la.lu_qr",
    feedback="A square matrix with independent columns has a QR factorisation too, with Q square and orthogonal. "
    "Nothing in the method should assume more rows than columns beyond T >= k.",
)
def square_qr(s):
    expect_qr(s, PLANNING.copy(), "gram_schmidt(Naledi's exposure matrix)")


@check(
    "gram_schmidt refuses columns that depend on the others",
    category="edge",
    concept="la.lu_qr",
    feedback="When a column is a combination of earlier ones, nothing is left after subtracting the projections, "
    "and dividing by its length would produce garbage. Compare that length with 1e-10 times the column's own "
    "length, and raise `ValueError`.",
)
def dependent(s):
    X, y = regression()
    twice = np.column_stack([X, 2.0 * X[:, 1]])
    summed = np.column_stack([X, X[:, 0] * 0.001 + X[:, 1] - X[:, 2]])
    expect.raises(ValueError, s.fn("gram_schmidt"), twice, what="gram_schmidt(X with MWEI's column repeated, doubled)")
    expect.raises(ValueError, s.fn("gram_schmidt"), summed, what="gram_schmidt(X with a column that combines the other three)")


@check(
    "back_substitute: upper-triangular systems, including 1 by 1",
    concept="la.linear_systems",
    feedback="Solve the last row first, where there is one unknown, then work upwards: each row's unknown is its "
    "right-hand side, less the terms in the unknowns already found, divided by the diagonal entry.",
)
def triangular(s):
    rng = np.random.default_rng(20261201)
    R = np.triu(rng.normal(size=(5, 5))) + 3 * np.eye(5)
    y = rng.normal(size=5)
    found = np.asarray(s.call("back_substitute", R, y), dtype=float)
    expect.true(found.shape == (5,), f"`back_substitute(R, y)` should have shape (5,), not {found.shape}.")
    expect.true(np.allclose(found, scipy.linalg.solve_triangular(R, y), rtol=1e-10, atol=1e-12),
                f"`back_substitute(R, y)` gave {np.round(found, 6).tolist()}; R x should equal y.")
    expect.true(np.allclose(np.asarray(s.call("back_substitute", np.array([[4.0]]), np.array([2.0])), dtype=float), [0.5]),
                "`back_substitute([[4.0]], [2.0])` should be [0.5].")


@check(
    "least_squares: Tobias's regression of Halberd on the ETF and bonds",
    category="numerical",
    concept="la.least_squares",
    feedback="The least-squares coefficients solve R beta = Q' b: multiply b by Q' first, then back-substitute. "
    "They should match `np.linalg.lstsq` to many digits on this well-conditioned regression.",
)
def regression_fit(s):
    X, y = regression()
    found = np.asarray(s.call("least_squares", X, y), dtype=float)
    expected = np.linalg.lstsq(X, y, rcond=None)[0]
    expect.true(found.shape == (3,), f"`least_squares(X, y)` should have shape (3,), not {found.shape}.")
    for k, name in enumerate(["the intercept", "the beta to MWEI", "the beta to SGBE"]):
        expect.close(float(found[k]), float(expected[k]), rel=1e-8, tol=1e-12, what=f"{name} from least_squares(X, y)")


@check(
    "least_squares on a square system is the exact solution",
    category="edge",
    concept="la.least_squares",
    feedback="When A is square and invertible the smallest possible residual is zero, so least squares must "
    "return the solution of A w = b itself.",
)
def square_fit(s):
    b = np.array([0.1, 0.35, 0.2, 0.15, 0.12, 0.08])
    found = np.asarray(s.call("least_squares", PLANNING.copy(), b), dtype=float)
    expect.true(np.allclose(found, np.linalg.solve(PLANNING, b), rtol=1e-9, atol=1e-12),
                "On Naledi's square system, `least_squares` should agree with `np.linalg.solve`.")


@check(
    "project: the residual is orthogonal to every column",
    concept="la.orthogonality",
    feedback="The projection is Q (Q' b), and the residual is b minus it. Every column of A then has a zero dot "
    "product with the residual (A' r = 0), and the fitted values and the residual add back up to b.",
)
def orthogonal(s):
    X, y = regression()
    result = s.call("project", X, y)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`project(X, y)` should return a pair `(fitted, residual)`, but gave {short(result)}.")
    fitted, residual = (np.asarray(x, dtype=float) for x in result)
    expect.true(fitted.shape == y.shape and residual.shape == y.shape, "`fitted` and `residual` should have the shape of y.")
    expect.true(np.allclose(fitted + residual, y, rtol=0, atol=1e-15), "`fitted + residual` should give back y.")
    scale = float(np.linalg.norm(X, axis=0).max() * np.linalg.norm(y))
    expect.true(float(np.abs(X.T @ residual).max()) < 1e-12 * scale,
                f"X' r should be zero, but its largest entry is {np.abs(X.T @ residual).max():.3g}.")
    expect.close(float(fitted @ fitted + residual @ residual), float(y @ y), rel=1e-10, what="|fitted|^2 + |residual|^2")


@check(
    "project: a vector already in the span is its own projection",
    category="edge",
    concept="la.orthogonality",
    feedback="If b is a combination of the columns of A, the nearest point in their span is b itself and the "
    "residual is zero, up to rounding.",
)
def in_span(s):
    X, y = regression()
    b = X @ np.array([0.0002, 1.1, -0.05])
    fitted, residual = (np.asarray(x, dtype=float) for x in s.call("project", X, b))
    expect.true(float(np.abs(residual).max()) < 1e-14, f"The residual should be zero; its largest entry is {np.abs(residual).max():.3g}.")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.lu_qr",
    feedback="Copy each column before subtracting projections from it (`A[:, j].copy()`), so that the caller's "
    "matrix is left as it was.",
)
def untouched(s):
    X, y = regression()
    s.expect_no_mutation("gram_schmidt", X)
    s.expect_no_mutation("least_squares", X, y)


@check(
    "Built by hand: no library solver inside",
    category="quality",
    concept="la.lu_qr",
    feedback="`np.linalg.qr`, `lstsq`, `solve`, `inv`, `pinv` and `svd`, and `scipy.linalg.solve_triangular`, are "
    "what the checks use to judge your functions. The point is to build the factorisation and the substitution "
    "yourself.",
)
def by_hand(s):
    for name in ("gram_schmidt", "back_substitute", "least_squares", "project"):
        node = s.function_node(name)
        if node is None:
            raise CheckFailed(f"I could not find a function called `{name}`.")
        found = {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)} & BANNED
        expect.true(not found, f"`{name}` calls {', '.join(sorted(found))}.")
