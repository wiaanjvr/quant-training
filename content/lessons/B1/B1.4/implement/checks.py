import ast
import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
SMALL = np.array([[0.01, 0.02, -0.01], [-0.02, 0.00, 0.01], [0.03, 0.01, 0.00], [0.00, -0.01, 0.02]])
BANNED = {
    "covariance_by_hand": {"@", "cov", "corrcoef", "dot", "matmul", "einsum", "inner", "tensordot", "outer", "linalg"},
    "covariance_matrix": {"cov", "corrcoef"},
    "correlation_from_covariance": {"corrcoef", "cov"},
    "quadratic_form": {"@", "dot", "matmul", "einsum", "inner", "tensordot", "outer", "linalg", "vdot"},
}


def fund_returns():
    """Daily returns of MWEI, HAEF, SGBE and KGLD from fund_prices.csv, read with csv only."""
    if "X" not in _CACHE:
        funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
        with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row["fund_id"] in funds]
        nav = {(row["date"], row["fund_id"]): float(row["nav"]) for row in rows}
        dates = sorted({row["date"] for row in rows})
        P = np.array([[nav[(d, f)] for f in funds] for d in dates])
        _CACHE["X"] = P[1:] / P[:-1] - 1
    return _CACHE["X"].copy()


def used(s, name):
    node = s.function_node(name)
    if node is None:
        raise CheckFailed(f"I could not find a function called `{name}`. Define it with `def` at the top level.")
    own = {n.name for n in ast.walk(s.tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    found = set()
    for n in ast.walk(node):
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.MatMult):
            found.add("@")
        elif isinstance(n, ast.Attribute):
            found.add(n.attr)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id not in own:
            found.add(n.func.id)
    return sorted(found & BANNED[name])


def expect_matrix(actual, expected, what):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        hint = " A (T, T) result means the covariance was taken between days, not assets." if actual.ndim == 2 and actual.shape[0] > expected.shape[0] else ""
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.{hint}")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), kind="closed_form", what=f"{what}{list(index)}")


@check(
    "covariance_by_hand: a small table worked from the definition",
    concept="la.covariance_matrix",
    feedback="For each pair of columns, add up the products of their deviations from their own means over the "
    "days and divide by T - 1. Dividing by T gives the population covariance, which is too small by a factor "
    "of (T - 1) / T.",
)
def by_hand_small(s):
    expect_matrix(s.call("covariance_by_hand", SMALL), np.cov(SMALL, rowvar=False), "covariance_by_hand(X)")


@check(
    "covariance_by_hand: the four funds over 782 days",
    concept="la.covariance_matrix",
    feedback="The result has one row and one column per fund: (4, 4). The days are what the sum runs over.",
)
def by_hand_funds(s):
    X = fund_returns()
    expect_matrix(s.call("covariance_by_hand", X), np.cov(X, rowvar=False), "covariance_by_hand(X)")


@check(
    "covariance_matrix: one product, the same answer",
    concept="la.matmul_shapes",
    feedback="Demean the columns, `X - X.mean(axis=0)`, then multiply the transpose by the demeaned matrix: "
    "(n, T) times (T, n) is (n, n). Multiplying the other way round, `centred @ centred.T`, gives (T, T), a matrix over days.",
)
def one_product(s):
    for X, label in ((SMALL, "covariance_matrix(small)"), (fund_returns(), "covariance_matrix(X)")):
        expect_matrix(s.call("covariance_matrix", X), np.cov(X, rowvar=False), label)


@check(
    "The covariance matrix is symmetric, with sample variances on its diagonal",
    category="numerical",
    concept="la.transpose",
    feedback="Entry [j, k] and entry [k, j] are the same sum, so the matrix equals its transpose. Its diagonal "
    "is each column's sample variance, `X.var(axis=0, ddof=1)`: NumPy's `var` and `std` divide by T unless "
    "you pass `ddof=1`.",
)
def symmetric_variances(s):
    X = fund_returns()
    S = s.call("covariance_matrix", X)
    expect_matrix(S, np.cov(X, rowvar=False), "covariance_matrix(X)")
    expect.true(np.allclose(S, S.T, rtol=0, atol=1e-18), "`covariance_matrix(X)` is not symmetric.")
    expect_matrix(np.diag(S), X.var(axis=0, ddof=1), "np.diag(covariance_matrix(X))")


@check(
    "A single day is refused, and a single asset works",
    category="edge",
    concept="la.covariance_matrix",
    feedback="With one asset the covariance matrix is (1, 1): its variance. With one day there is no sample "
    "variance at all (T - 1 is zero), so both functions should raise `ValueError` rather than divide by zero.",
)
def thin(s):
    X = fund_returns()[:, :1]
    expect_matrix(s.call("covariance_matrix", X), np.cov(X, rowvar=False).reshape(1, 1), "covariance_matrix(one asset)")
    expect_matrix(s.call("covariance_by_hand", X[:20]), np.cov(X[:20], rowvar=False).reshape(1, 1), "covariance_by_hand(one asset, 20 days)")
    for name in ("covariance_matrix", "covariance_by_hand"):
        expect.raises(ValueError, s.fn(name), SMALL[:1], what=f"{name}(a single day)")


@check(
    "correlation_from_covariance: ones on the diagonal, and NumPy's correlations",
    concept="la.correlation_matrix",
    feedback="Divide entry [j, k] by the product of the two volatilities, the square roots of Sigma[j, j] and "
    "Sigma[k, k]. Broadcasting does it in one line: a column of volatilities and a row of volatilities.",
)
def correlation(s):
    X = fund_returns()
    C = s.call("correlation_from_covariance", np.cov(X, rowvar=False))
    expect_matrix(C, np.corrcoef(X, rowvar=False), "correlation_from_covariance(Sigma)")
    Sigma = np.array([[0.0004, -0.00003], [-0.00003, 0.000025]])
    expect_matrix(s.call("correlation_from_covariance", Sigma), [[1.0, -0.3], [-0.3, 1.0]], "correlation_from_covariance(two funds)")


@check(
    "quadratic_form: w' Sigma w, and Sigma[j, j] for a single asset",
    concept="la.quadratic_forms",
    feedback="Every pair of weights times the matching entry, added up: the diagonal terms w_i squared times a "
    "variance, and every off-diagonal pair counted from both sides. A weight of one on asset j and zero "
    "elsewhere picks out Sigma[j, j] alone.",
)
def quadratic(s):
    Sigma = np.cov(fund_returns(), rowvar=False)
    w = np.array([0.40, 0.15, 0.35, 0.10])
    expect.close(s.call("quadratic_form", w, Sigma), float(w @ Sigma @ w), kind="closed_form", what="quadratic_form(w, Sigma)")
    expect.close(s.call("quadratic_form", np.array([0.0, 0.0, 1.0, 0.0]), Sigma), float(Sigma[2, 2]), kind="closed_form",
                 what="quadratic_form(np.array([0.0, 0.0, 1.0, 0.0]), Sigma)")
    two = np.array([[0.04, -0.003], [-0.003, 0.0025]])
    expect.close(s.call("quadratic_form", np.array([0.6, 0.4]), two), 0.01336, kind="closed_form",
                 what="quadratic_form(np.array([0.6, 0.4]), Sigma for the equity and bond funds)")


@check(
    "The portfolio's variance equals the variance of its own returns",
    category="numerical",
    concept="la.quadratic_forms",
    feedback="w' Sigma w is not an approximation: with the sample covariance, it equals the sample variance "
    "(ddof=1) of the daily portfolio returns X @ w, to rounding.",
)
def identity(s):
    X = fund_returns()
    w = np.array([0.40, 0.15, 0.35, 0.10])
    Sigma = s.call("covariance_matrix", X)
    expect.close(s.call("quadratic_form", w, Sigma), float((X @ w).var(ddof=1)), kind="closed_form",
                 what="quadratic_form(w, covariance_matrix(X))")


@check(
    "Built as specified: by hand where asked, without np.cov or np.corrcoef",
    category="quality",
    concept="la.covariance_matrix",
    feedback="`covariance_by_hand` and `quadratic_form` should show the sums that `@` hides; none of the four "
    "may call `np.cov` or `np.corrcoef`, whose results the checks use to judge yours.",
)
def as_specified(s):
    for name in BANNED:
        found = used(s, name)
        expect.true(not found, f"`{name}` uses {', '.join('`' + f + '`' for f in found)}, which this exercise rules out.")
