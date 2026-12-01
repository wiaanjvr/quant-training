import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def sleeve():
    """The sleeve's tickers, its daily covariance matrix and ACC0040's weights over it, read with csv only."""
    if "sleeve" not in _CACHE:
        with open("equity_sleeve.csv", encoding="utf-8", newline="") as handle:
            tickers = [row["ticker"] for row in csv.DictReader(handle)]
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row["ticker"] in tickers]
        close = {(row["date"], row["ticker"]): float(row["close"]) for row in rows}
        dates = sorted({row["date"] for row in rows})
        P = np.array([[close[(d, t)] for t in tickers] for d in dates])
        X = P[1:] / P[:-1] - 1
        D = X - X.mean(axis=0)
        Sigma = D.T @ D / (len(X) - 1)
        w = np.zeros(len(tickers))
        with open("holdings.csv", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["account_id"] == "ACC0040":
                    w[tickers.index(row["ticker"])] = float(row["market_value"])
        _CACHE["sleeve"] = (tickers, Sigma, w / w.sum())
    tickers, Sigma, w = _CACHE["sleeve"]
    return list(tickers), Sigma.copy(), w.copy()


def equicorrelation(n=6, sigma=0.015, rho=0.4):
    """n assets with one volatility and one correlation: eigenvalue (1 + (n-1) rho) sigma^2 once, (1 - rho) sigma^2 n-1 times."""
    C = np.full((n, n), rho)
    np.fill_diagonal(C, 1.0)
    return C * sigma**2


def grouped(values, parts, tol=1e-12):
    """Sum the parts over groups of equal eigenvalues, which is all that is defined when eigenvalues repeat."""
    groups = []
    for value, part in zip(values, parts):
        if groups and abs(groups[-1][0] - value) <= tol * max(1.0, abs(value)) + 1e-18:
            groups[-1][1] += part
        else:
            groups.append([value, part])
    return [g[1] for g in groups]


def parts_of(s, w, Sigma, what):
    found = s.call("variance_by_direction", w, Sigma)
    found = np.asarray(found, dtype=float) if found is not None else None
    if found is None or found.shape != (Sigma.shape[0],):
        raise CheckFailed(f"`{what}` should give one part per eigenvector, shape {(Sigma.shape[0],)}, but gave {short(found)}.")
    return found


def expect_parts(s, w, Sigma, what):
    values, V = np.linalg.eigh(Sigma)
    values, V = values[::-1], V[:, ::-1]
    reference = values * (V.T @ w) ** 2
    found = parts_of(s, w, Sigma, what)
    expect.true((found >= -1e-18).all(), f"`{what}` has a negative part; each part is an eigenvalue times a square.")
    total = float(w @ Sigma @ w)
    expect.close(float(found.sum()), total, kind="numerical", what=f"{what}.sum(), which should be w' Sigma w")
    for k, (a, b) in enumerate(zip(grouped(values, found), grouped(values, reference))):
        expect.close(float(a), float(b), rel=1e-6, tol=1e-9 * total, what=f"{what}, part {k} (largest eigenvalue first)")
    return found


@check(
    "variance_by_direction: the equally weighted sleeve, largest eigenvalue first",
    concept="la.symmetric_eigen",
    feedback="Write w in eigenvector coordinates, V' w. The variance is the sum of each eigenvalue times its "
    "coordinate squared, so the parts are those terms. `eigh` lists eigenvalues in ascending order: reverse "
    "the eigenvalues and the eigenvector columns together.",
)
def equal_weights(s):
    tickers, Sigma, w = sleeve()
    expect_parts(s, np.full(len(tickers), 1 / len(tickers)), Sigma, "variance_by_direction(equal weights, Sigma)")


@check(
    "variance_by_direction: ACC0040's parts add up to its variance",
    concept="la.quadratic_forms",
    feedback="The parts lambda_k (v_k' w)^2 add up to w' Sigma w for any w, because the eigenvectors are "
    "orthonormal. If yours do not, check that you used the columns of V, not its rows.",
)
def account(s):
    tickers, Sigma, w = sleeve()
    expect_parts(s, w, Sigma, "variance_by_direction(ACC0040, Sigma)")


@check(
    "market_share: the equally weighted sleeve and ACC0040",
    concept="la.eigen",
    feedback="The share is the part along the top eigenvector divided by the portfolio's whole variance, "
    "w' Sigma w: a fraction between 0 and 1.",
)
def shares(s):
    tickers, Sigma, w = sleeve()
    values, V = np.linalg.eigh(Sigma)
    for weights, label in ((np.full(len(tickers), 1 / len(tickers)), "equal weights"), (w, "ACC0040")):
        expected = float(values[-1] * (V[:, -1] @ weights) ** 2 / (weights @ Sigma @ weights))
        expect.close(s.call("market_share", weights, Sigma), expected, kind="numerical", what=f"market_share({label}, Sigma)")


@check(
    "least_risky: the smallest eigenvalue and a unit eigenvector for it",
    concept="la.eigen",
    feedback="The least variance any unit-length combination can have is the smallest eigenvalue, reached along "
    "its eigenvector. `eigh` puts it first. Either sign of the vector is correct.",
)
def least(s):
    tickers, Sigma, w = sleeve()
    result = s.call("least_risky", Sigma)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`least_risky(Sigma)` should return a pair `(variance, v)`, but gave {short(result)}.")
    variance, v = float(result[0]), np.asarray(result[1], dtype=float)
    values = np.linalg.eigvalsh(Sigma)
    expect.close(variance, float(values[0]), kind="numerical", what="the variance from least_risky(Sigma)")
    expect.close(float(np.linalg.norm(v)), 1.0, kind="numerical", what="the length of v from least_risky(Sigma)")
    residual = float(np.abs(Sigma @ v - values[0] * v).max())
    expect.true(residual < 1e-12, f"`Sigma @ v` differs from `variance * v` by {residual:.3g}: v is not an eigenvector for the smallest eigenvalue.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.symmetric_eigen",
    feedback="A hidden case uses assets with one volatility and one correlation, so all but one eigenvalue are "
    "equal. Within a repeated eigenvalue the eigenvectors are not unique: any orthonormal set spanning the same "
    "space is correct, and only the total variance over the group is defined. Do not rely on particular "
    "eigenvector entries; rely on eigenvalues, squares and sums. The set must be orthonormal: `np.linalg.eigh` "
    "guarantees that for a symmetric matrix, while `np.linalg.eig` does not within a repeated eigenvalue.",
)
def repeated(s):
    Sigma = equicorrelation()
    n = Sigma.shape[0]
    for w in (np.full(n, 1 / n), np.array([0.4, 0.3, 0.1, 0.1, 0.05, 0.05])):
        expect_parts(s, w, Sigma, "variance_by_direction(...)")
    expect.close(s.call("market_share", np.full(n, 1 / n), Sigma), 1.0, kind="numerical", what="market_share(...)")
    single = np.zeros(n)
    single[0] = 1.0
    expect.close(s.call("market_share", single, Sigma), (1 + (n - 1) * 0.4) / n, kind="numerical", what="market_share(...)")
    result = s.call("least_risky", Sigma)
    variance, v = float(result[0]), np.asarray(result[1], dtype=float)
    expect.close(variance, 0.6 * 0.015**2, kind="numerical", what="least_risky(...)")
    expect.true(abs(np.linalg.norm(v) - 1) < 1e-9 and np.abs(Sigma @ v - variance * v).max() < 1e-15,
                "least_risky(...) did not return a unit eigenvector for the smallest eigenvalue.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.linear_combinations",
    feedback="A hidden case uses a long-short portfolio built at right angles to the market direction, and the "
    "same portfolio with every sign reversed. Its market share is zero, and reversing every weight changes "
    "no part of its variance, because each part is a square.",
)
def long_short(s):
    tickers, Sigma, w = sleeve()
    values, V = np.linalg.eigh(Sigma)
    hedge = V[:, -2] + V[:, -3]
    expect.close(s.call("market_share", hedge, Sigma), 0.0, tol=1e-9, what="market_share(...)")
    first = parts_of(s, hedge, Sigma, "variance_by_direction(...)")
    flipped = parts_of(s, -hedge, Sigma, "variance_by_direction(...)")
    expect.true(np.allclose(first, flipped, rtol=1e-9, atol=1e-20), "variance_by_direction(...) changed when every weight changed sign.")
    expect_parts(s, hedge, Sigma, "variance_by_direction(...)")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.covariance_matrix",
    feedback="Ingrid runs all three functions on the same matrix. Sort and reverse copies of the eigenvalues and "
    "eigenvectors; never write into `Sigma` or `w`.",
)
def untouched(s):
    tickers, Sigma, w = sleeve()
    s.expect_no_mutation("variance_by_direction", w, Sigma)
    s.expect_no_mutation("market_share", w, Sigma)
    s.expect_no_mutation("least_risky", Sigma)
