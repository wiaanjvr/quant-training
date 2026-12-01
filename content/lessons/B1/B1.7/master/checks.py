import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def data():
    """The drivers F (782, 4) and the sleeve's returns Y (782, 40), read with csv only."""
    if "F" not in _CACHE:
        with open("equity_sleeve.csv", encoding="utf-8", newline="") as handle:
            tickers = [row["ticker"] for row in csv.DictReader(handle)]
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row["ticker"] in tickers]
        close = {(row["date"], row["ticker"]): float(row["close"]) for row in rows}
        dates = sorted({row["date"] for row in rows})
        P = np.array([[close[(d, t)] for t in tickers] for d in dates])
        funds = ["MWEI", "SGBE", "KGLD", "CPIT"]
        with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
            nav = {(row["date"], row["fund_id"]): float(row["nav"]) for row in csv.DictReader(handle) if row["fund_id"] in funds}
        N = np.array([[nav[(d, f)] for f in funds] for d in dates])
        _CACHE["F"], _CACHE["Y"], _CACHE["tickers"] = N[1:] / N[:-1] - 1, P[1:] / P[:-1] - 1, tickers
    return _CACHE["F"].copy(), _CACHE["Y"].copy(), list(_CACHE["tickers"])


def reference(F, Y):
    """Coefficients by NumPy's SVD-based least squares, independently of QR."""
    X = np.column_stack([np.ones(len(F)), F])
    coefficients = np.linalg.lstsq(X, Y, rcond=None)[0]
    resid = Y - X @ coefficients
    r2 = 1 - (resid**2).sum(axis=0) / ((Y - Y.mean(axis=0)) ** 2).sum(axis=0)
    return coefficients[1:], resid, r2


def array_of(s, name, F, Y, shape, what):
    found = s.call(name, F, Y)
    found = np.asarray(found, dtype=float) if found is not None else None
    if found is None or found.shape != shape:
        raise CheckFailed(f"`{what}` should have shape {shape}, but gave {short(found)}.")
    return found


def near_copies():
    rng = np.random.default_rng(20261208)
    T = 500
    f1 = rng.normal(0, 0.01, T)
    F = np.column_stack([f1, f1 + rng.normal(0, 1e-8, T), rng.normal(0, 0.005, T)])
    Y = F @ np.array([[0.7, 0.2], [0.4, 0.9], [-0.3, 0.1]]) + rng.normal(0, 0.002, (T, 2))
    return F, Y


@check(
    "factor_betas: the forty names on the four drivers",
    concept="la.least_squares",
    feedback="Each name is regressed on a column of ones and the four drivers, and the betas are the coefficients "
    "after the intercept: four rows, one column per name. Leaving out the intercept changes every beta.",
)
def betas(s):
    F, Y, tickers = data()
    found = array_of(s, "factor_betas", F, Y, (4, 40), "factor_betas(F, Y)")
    expected, _, _ = reference(F, Y)
    bad = ~np.isclose(found, expected, rtol=1e-7, atol=1e-10)
    if bad.any():
        i, j = (int(k) for k in np.argwhere(bad)[0])
        expect.close(float(found[i, j]), float(expected[i, j]), rel=1e-7, what=f"factor_betas(F, Y)[{i}, {j}] ({tickers[j]})")


@check(
    "r_squared: the share of each name's variance the drivers explain",
    concept="la.least_squares",
    feedback="R squared is one minus the residual sum of squares over the sum of squares about the name's own mean. "
    "It lies between 0 and 1 when the regression has an intercept; for Garrowby Bank it is about 0.65.",
)
def r2(s):
    F, Y, tickers = data()
    found = array_of(s, "r_squared", F, Y, (40,), "r_squared(F, Y)")
    _, _, expected = reference(F, Y)
    for j in range(40):
        expect.close(float(found[j]), float(expected[j]), rel=1e-8, tol=1e-10, what=f"r_squared(F, Y) for {tickers[j]}")


@check(
    "residuals: orthogonal to every driver, and adding up to zero",
    concept="la.orthogonality",
    feedback="The residuals are the returns minus their projection onto the span of [1, F]. Each column is then "
    "orthogonal to the column of ones, so it adds up to zero, and to every driver.",
)
def orthogonal(s):
    F, Y, tickers = data()
    found = array_of(s, "residuals", F, Y, Y.shape, "residuals(F, Y)")
    _, expected, _ = reference(F, Y)
    expect.true(np.allclose(found, expected, rtol=1e-7, atol=1e-12), "`residuals(F, Y)` differ from the least-squares residuals.")
    X = np.column_stack([np.ones(len(F)), F])
    worst = float(np.abs(X.T @ found).max())
    # Relative to the sizes involved: the SVD inside lstsq leaves X' r near 2e-12 here, QR near 1e-15.
    scale = float(np.linalg.norm(X, axis=0).max() * np.linalg.norm(Y, axis=0).max())
    expect.true(worst < 1e-12 * scale, f"The residuals are not orthogonal to [1, F]: the largest entry of X' r is {worst:.3g}.")


@check(
    "Adding a constant to the returns changes no beta and no R squared",
    category="edge",
    concept="la.least_squares",
    feedback="With an intercept in every regression, a constant added to an asset's returns, or to a driver's, is "
    "absorbed by the intercept. If a beta moves, the column of ones is missing from the design matrix.",
)
def shift(s):
    F, Y, tickers = data()
    base = array_of(s, "factor_betas", F, Y, (4, 40), "factor_betas(F, Y)")
    moved = array_of(s, "factor_betas", F + 0.001, Y + 0.002, (4, 40), "factor_betas(F + 0.001, Y + 0.002)")
    expect.true(np.allclose(base, moved, rtol=1e-6, atol=1e-9), "Shifting every return by a constant changed the betas.")
    r_base = array_of(s, "r_squared", F, Y, (40,), "r_squared(F, Y)")
    r_moved = array_of(s, "r_squared", F, Y + 0.002, (40,), "r_squared(F, Y + 0.002)")
    expect.true(np.allclose(r_base, r_moved, rtol=1e-8, atol=1e-10), "Shifting every return by a constant changed R squared.")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="la.lu_qr",
    feedback="Build the design matrix as a new array, for example with `np.column_stack`; never write into `F` or `Y`.",
)
def untouched(s):
    F, Y, tickers = data()
    s.expect_no_mutation("factor_betas", F, Y)
    s.expect_no_mutation("residuals", F, Y)
    s.expect_no_mutation("r_squared", F, Y)


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="la.lu_qr",
    feedback="A hidden case passes two drivers that are almost exact copies of each other, so the design matrix has "
    "a condition number near 1e8. Forming X'X squares that to about 1e16 and destroys every digit; a factorisation "
    "of X itself (QR, or the SVD inside lstsq) keeps the coefficients accurate.",
)
def near_copy_drivers(s):
    F, Y = near_copies()
    found = array_of(s, "factor_betas", F, Y, (3, 2), "factor_betas(...)")
    expected, _, _ = reference(F, Y)
    gap = float(np.abs(found - expected).max())
    scale = float(np.abs(expected).max())
    expect.true(gap <= 1e-6 * scale, f"`factor_betas(...)` is off by {gap:.3g} on coefficients of size {scale:.3g}.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.orthogonality",
    feedback="A hidden case is an asset that is exactly a constant plus a combination of the drivers. Its projection "
    "is the asset itself: residuals of zero, R squared of one, and the betas recovered exactly.",
)
def exact(s):
    F, Y, tickers = data()
    y = (0.0002 + F @ np.array([0.8, -0.3, 0.1, 0.25]))[:, None]
    found = array_of(s, "factor_betas", F, y, (4, 1), "factor_betas(...)")
    expect.true(np.allclose(found[:, 0], [0.8, -0.3, 0.1, 0.25], rtol=1e-9, atol=1e-12), "The betas of an exactly explained asset were not recovered.")
    expect.close(float(array_of(s, "r_squared", F, y, (1,), "r_squared(...)")[0]), 1.0, tol=1e-10, what="r_squared(...)")
    expect.true(float(np.abs(array_of(s, "residuals", F, y, y.shape, "residuals(...)")).max()) < 1e-13,
                "The residuals of an exactly explained asset should be zero.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.least_squares",
    feedback="A hidden case passes a single driver and a single asset, each as a one-column array. The shapes follow "
    "the specification: (1, 1) for the betas, (1,) for R squared and (T, 1) for the residuals.",
)
def single(s):
    F, Y, tickers = data()
    f, y = F[:, :1], Y[:, 5:6]
    expected, resid, r2 = reference(f, y)
    found = array_of(s, "factor_betas", f, y, (1, 1), "factor_betas(...)")
    expect.close(float(found[0, 0]), float(expected[0, 0]), rel=1e-8, what="factor_betas(...)")
    expect.close(float(array_of(s, "r_squared", f, y, (1,), "r_squared(...)")[0]), float(r2[0]), rel=1e-8, what="r_squared(...)")
    expect.true(np.allclose(array_of(s, "residuals", f, y, y.shape, "residuals(...)"), resid, rtol=1e-7, atol=1e-12),
                "residuals(...) differ for a single driver.")
