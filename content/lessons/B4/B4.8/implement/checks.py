import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_stc = _p[_p["ticker"] == "STC"].set_index("date")["close"].pct_change()
_m = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
_pair = pd.concat([_stc, _m], axis=1).dropna()
Y_STC = _pair.iloc[:, 0].to_numpy()
X_STC = np.column_stack([np.ones(len(_pair)), _pair.iloc[:, 1].to_numpy()])


def vif_reference(F):
    """The diagonal of the inverse correlation matrix: a route that runs no regressions."""
    return np.diag(np.linalg.inv(np.corrcoef(np.asarray(F, dtype=float).T)))


def sandwich_reference(X, y, lags):
    """Observation by observation, with explicit outer products: no matrix tricks shared with the brief's hints."""
    X, y = np.asarray(X, dtype=float), np.asarray(y, dtype=float)
    q, r = np.linalg.qr(X)
    coef = np.linalg.solve(r, q.T @ y)
    e = y - X @ coef
    n, k = X.shape
    S = np.zeros((k, k))
    for t in range(n):
        S += e[t] ** 2 * np.outer(X[t], X[t])
    for lag in range(1, lags + 1):
        w = 1 - lag / (lags + 1)
        for t in range(lag, n):
            S += w * e[t] * e[t - lag] * (np.outer(X[t], X[t - lag]) + np.outer(X[t - lag], X[t]))
    r_inv = np.linalg.inv(r)
    bread = r_inv @ r_inv.T
    return np.sqrt(np.diag(bread @ S @ bread))


def simulated(seed, n=60):
    rng = np.random.default_rng(seed)
    x1 = rng.normal(0, 1, n)
    x2 = 0.7 * x1 + rng.normal(0, 0.5, n)
    x3 = rng.normal(0, 1, n)
    e = rng.normal(0, 1, n) * (0.5 + np.abs(x1))
    e[1:] += 0.6 * e[:-1]
    y = 0.3 + 1.0 * x1 - 0.5 * x2 + 0.2 * x3 + e
    return np.column_stack([x1, x2, x3]), np.column_stack([np.ones(n), x1, x2, x3]), y


def array_of(s, name, args, size, label):
    got = s.call(name, *args)
    values = np.asarray(got, dtype=float).ravel() if isinstance(got, (list, tuple, np.ndarray)) else None
    expect.true(values is not None and values.shape == (size,),
                f"`{name}({label})` should return an array of {size} values, but it returned {short(got)}.")
    return values


def agree(got, want, name, label):
    for i, (a, b) in enumerate(zip(got, want)):
        expect.close(a, b, kind="numerical", what=f"{name}({label})[{i}]")


@check("vif agrees with the inverse correlation matrix", concept="stat.multicollinearity",
       feedback="Regress each column on a column of ones and all the other columns, take that regression's R-squared, "
       "and return 1 / (1 - R-squared) for each column.")
def vif_basic(s):
    F, _, _ = simulated(20261281)
    agree(array_of(s, "vif", (F,), 3, "three regressors"), vif_reference(F), "vif", "three regressors")


@check("Unrelated regressors have a VIF of exactly 1; units do not matter", category="edge", concept="stat.multicollinearity",
       feedback="A regressor uncorrelated with the others has R_j squared of 0 and a VIF of 1. Rescaling a column changes "
       "nothing, because R-squared has no units. Remember the intercept in each auxiliary regression.")
def vif_edges(s):
    a = np.array([1.0, -1.0, 1.0, -1.0, 1.0, -1.0, 1.0, -1.0]) + 5.0
    b = np.array([1.0, 1.0, -1.0, -1.0, 1.0, 1.0, -1.0, -1.0]) - 2.0
    c = np.array([1.0, 1.0, 1.0, 1.0, -1.0, -1.0, -1.0, -1.0]) + 0.5
    agree(array_of(s, "vif", (np.column_stack([a, b, c]),), 3, "three unrelated columns with non-zero means"),
          [1.0, 1.0, 1.0], "vif", "three unrelated columns with non-zero means")
    F, _, _ = simulated(20261282)
    agree(array_of(s, "vif", (F * np.array([100.0, 0.01, 7.0]),), 3, "rescaled columns"), vif_reference(F), "vif", "rescaled columns")


@check("white_se agrees with a sum over observations", concept="stat.heteroscedasticity",
       feedback="Fit by OLS, then put the sum of e_t squared times x_t x_t' between two copies of (X'X)^-1, and take the "
       "square root of the diagonal. No n / (n - k) factor.")
def white_basic(s):
    _, X, y = simulated(20261283)
    agree(array_of(s, "white_se", (X, y), 4, "four columns"), sandwich_reference(X, y, 0), "white_se", "four columns")


@check("White's standard errors for Stanmore's beta", concept="stat.heteroscedasticity",
       feedback="STC's daily returns on the index's, with an intercept: the robust standard error of beta is about 17% "
       "larger than the classical one.")
def white_stc(s):
    agree(array_of(s, "white_se", (X_STC, Y_STC), 2, "stanmore"), sandwich_reference(X_STC, Y_STC, 0), "white_se", "stanmore")


@check("newey_west_se agrees with a sum over pairs of observations", concept="stat.autocorrelated_errors",
       feedback="For each lag l from 1 to L, add (1 - l / (L + 1)) times the sum over t of e_t e_(t-l) (x_t x_(t-l)' + "
       "x_(t-l) x_t'): both orders of each pair, so that the middle stays symmetric.")
def nw_basic(s):
    _, X, y = simulated(20261284)
    agree(array_of(s, "newey_west_se", (X, y, 4), 4, "four columns, 4 lags"), sandwich_reference(X, y, 4),
          "newey_west_se", "four columns, 4 lags")


@check("With no lags, Newey-West is White", category="edge", concept="stat.autocorrelated_errors",
       feedback="When `lags` is 0 the sum over lags is empty, and the result must be exactly White's standard errors.")
def nw_zero(s):
    _, X, y = simulated(20261285)
    agree(array_of(s, "newey_west_se", (X, y, 0), 4, "four columns, 0 lags"), sandwich_reference(X, y, 0),
          "newey_west_se", "four columns, 0 lags")


@check("Newey-West for Stanmore, 5 and 21 lags", concept="stat.autocorrelated_errors",
       feedback="The same calculation on 782 daily returns. The lag weights fall from 1 - 1/(L + 1) to 1 - L/(L + 1).")
def nw_stc(s):
    for lags in (5, 21):
        agree(array_of(s, "newey_west_se", (X_STC, Y_STC, lags), 2, f"stanmore, {lags} lags"),
              sandwich_reference(X_STC, Y_STC, lags), "newey_west_se", f"stanmore, {lags} lags")


@check("Lists are accepted and nothing is changed", category="quality", concept="stat.multicollinearity",
       feedback="Convert inputs into new float arrays; never overwrite a column of the caller's matrix while building an "
       "auxiliary regression.")
def no_mutation(s):
    F, X, y = simulated(20261286, n=20)
    s.expect_no_mutation("vif", F.copy())
    s.expect_no_mutation("newey_west_se", X.copy(), y.copy(), 3)
    array_of(s, "white_se", (X.tolist(), y.tolist()), 4, "lists")
