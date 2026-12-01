import csv

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def sleeve():
    with open("equity_sleeve.csv", encoding="utf-8", newline="") as handle:
        return [row["ticker"] for row in csv.DictReader(handle)]


def returns(tickers):
    """Simple daily returns for the tickers, read with csv only: (782, n)."""
    if "close" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        _CACHE["close"] = {(row["date"], row["ticker"]): float(row["close"]) for row in rows}
        _CACHE["dates"] = sorted({row["date"] for row in rows})
    close, dates = _CACHE["close"], _CACHE["dates"]
    P = np.array([[close[(d, t)] for t in tickers] for d in dates])
    return P[1:] / P[:-1] - 1


def reference_sigma(tickers):
    X = returns(tickers)
    D = X - X.mean(axis=0)
    return D.T @ D / (len(X) - 1)


def expect_matrix(actual, expected, what):
    expected = np.asarray(expected, dtype=float)
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    bad = ~np.isclose(actual, expected, rtol=1e-9, atol=1e-15)
    if bad.any():
        index = tuple(int(i) for i in np.argwhere(bad)[0])
        expect.close(float(actual[index]), float(expected[index]), kind="closed_form", what=f"{what}{list(index)}")


def combination(s, Sigma, what):
    result = s.call("riskiest_combination", Sigma)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`{what}` should return a pair `(variance, v)`, but it gave {short(result)}.")
    variance, v = result
    v = np.asarray(v, dtype=float)
    expect.true(v.shape == (Sigma.shape[0],), f"The vector from `{what}` should have shape {(Sigma.shape[0],)}, not {v.shape}.")
    return float(variance), v


@check(
    "sleeve_covariance: forty names, in the order given",
    concept="la.covariance_matrix",
    feedback="Pivot the prices to dates by tickers, select the tickers in the order you are given, take simple "
    "daily returns with `pct_change(fill_method=None)`, drop the first row, and take the sample covariance "
    "(ddof=1). The result is (n, n), one row and column per ticker.",
)
def covariance(s):
    tickers = sleeve()
    expect_matrix(s.call("sleeve_covariance", pd.read_csv("prices.csv"), tickers), reference_sigma(tickers), "sleeve_covariance(prices, tickers)")
    few = ["YRP", "ABE", "PNF", "GRB", "CGP"]
    expect_matrix(s.call("sleeve_covariance", pd.read_csv("prices.csv"), few), reference_sigma(few), "sleeve_covariance(prices, five tickers)")


@check(
    "riskiest_combination: the largest eigenvalue, not the first one eigh returns",
    concept="la.symmetric_eigen",
    feedback="`np.linalg.eigh` returns the eigenvalues in ascending order, with matching eigenvectors as columns. "
    "The riskiest direction is the last eigenvalue and the last column, `vectors[:, -1]`, not the last row.",
)
def largest(s):
    S = reference_sigma(sleeve())
    variance, v = combination(s, S, "riskiest_combination(Sigma)")
    values, vectors = np.linalg.eigh(S)
    expect.close(variance, float(values[-1]), kind="numerical", what="the variance from riskiest_combination(Sigma)")
    expect.close(float(np.linalg.norm(v)), 1.0, kind="numerical", what="the length of v")
    residual = float(np.abs(S @ v - values[-1] * v).max())
    expect.true(residual < 1e-12, f"`Sigma @ v` differs from `variance * v` by {residual:.3g}: v is not the top eigenvector.")


@check(
    "riskiest_combination: signed so that the entries add up to a positive number",
    concept="la.eigen",
    feedback="If v is an eigenvector, so is -v, and a solver may return either. Fix the sign by the stated "
    "convention: multiply by -1 when the entries add up to a negative number.",
)
def signed(s):
    for S in (reference_sigma(sleeve()), np.array([[2.25, 0.72], [0.72, 0.64]]), np.array([[0.04, -0.015], [-0.015, 0.01]])):
        variance, v = combination(s, S, "riskiest_combination(Sigma)")
        expect.true(v.sum() > 0, f"The entries of v from `riskiest_combination` add up to {v.sum():.4g}; they should add up to a positive number.")


@check(
    "The variance of the sleeve combined with v is the top eigenvalue",
    category="numerical",
    concept="la.quadratic_forms",
    feedback="An eigenvalue of a covariance matrix is the variance of the combination its eigenvector describes: "
    "the sample variance (ddof=1) of the daily returns X @ v equals v' Sigma v, which equals lambda for a unit "
    "eigenvector.",
)
def variance_of_combination(s):
    tickers = sleeve()
    X = returns(tickers)
    variance, v = combination(s, reference_sigma(tickers), "riskiest_combination(Sigma)")
    expect.close(float((X @ v).var(ddof=1)), variance, kind="numerical", what="the sample variance of X @ v")


@check(
    "share_of_variance: the top eigenvalue over the trace",
    concept="la.symmetric_eigen",
    feedback="The eigenvalues of a covariance matrix add up to its trace, the total of the variances. The share "
    "is the largest eigenvalue divided by that total: a fraction between 0 and 1.",
)
def share(s):
    S = reference_sigma(sleeve())
    expect.close(s.call("share_of_variance", S), float(np.linalg.eigvalsh(S)[-1] / np.trace(S)), kind="numerical",
                 what="share_of_variance(Sigma)")
    two = np.array([[0.04, 0.012], [0.012, 0.09]])
    expect.close(s.call("share_of_variance", two), float(np.linalg.eigvalsh(two)[-1] / 0.13), kind="numerical",
                 what="share_of_variance(two funds)")


@check(
    "as_portfolio: weights that add up to one",
    concept="la.linear_combinations",
    feedback="Scaling a direction does not change it. Divide every entry by their sum, so that the weights add up "
    "to one; the eigenvector's own scale, unit length, is not a portfolio.",
)
def portfolio(s):
    variance, v = combination(s, reference_sigma(sleeve()), "riskiest_combination(Sigma)")
    w = s.call("as_portfolio", v)
    expect.true(isinstance(w, np.ndarray) and w.shape == v.shape, f"`as_portfolio(v)` should be an array like v, not {short(w)}.")
    expect.close(float(w.sum()), 1.0, kind="closed_form", what="as_portfolio(v).sum()")
    expect.true(np.allclose(w, v / v.sum(), rtol=1e-12, atol=0), "`as_portfolio(v)` should be v divided by the sum of its entries.")


@check(
    "as_portfolio refuses a long-short combination",
    category="edge",
    concept="la.linear_combinations",
    feedback="A combination whose entries add up to zero, such as long one share and short another in equal size, "
    "has no fully invested version: dividing by its sum would blow up. Raise `ValueError` when the sum is "
    "below 1e-8 in absolute value.",
)
def long_short(s):
    expect.raises(ValueError, s.fn("as_portfolio"), np.array([1.0, -1.0]) / np.sqrt(2), what="as_portfolio(np.array([1, -1]) / sqrt(2))")
    expect.raises(ValueError, s.fn("as_portfolio"), np.array([0.5, -0.5, 0.5, -0.5]), what="as_portfolio(np.array([0.5, -0.5, 0.5, -0.5]))")
