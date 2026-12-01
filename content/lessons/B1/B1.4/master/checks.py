import csv

import numpy as np

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
W_FLAGSHIP = np.array([0.40, 0.15, 0.35, 0.10])


def flagship_sigma():
    if "flagship" not in _CACHE:
        funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
        with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row["fund_id"] in funds]
        nav = {(row["date"], row["fund_id"]): float(row["nav"]) for row in rows}
        dates = sorted({row["date"] for row in rows})
        P = np.array([[nav[(d, f)] for f in funds] for d in dates])
        _CACHE["flagship"] = np.cov(P[1:] / P[:-1] - 1, rowvar=False)
    return _CACHE["flagship"].copy()


def account_sigma():
    """ACC0053's weights and the daily sample covariance of its ten holdings."""
    if "account" not in _CACHE:
        with open("holdings.csv", encoding="utf-8", newline="") as handle:
            rows = [row for row in csv.DictReader(handle) if row["account_id"] == "ACC0053"]
        tickers = [row["ticker"] for row in rows]
        values = np.array([float(row["market_value"]) for row in rows])
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            prices = [row for row in csv.DictReader(handle) if row["ticker"] in tickers]
        close = {(row["date"], row["ticker"]): float(row["close"]) for row in prices}
        dates = sorted({row["date"] for row in prices})
        P = np.array([[close[(d, t)] for t in tickers] for d in dates])
        _CACHE["account"] = (values / values.sum(), np.cov(P[1:] / P[:-1] - 1, rowvar=False))
    w, S = _CACHE["account"]
    return w.copy(), S.copy()


def reference_contributions(w, S):
    n = len(w)
    total = sum(w[i] * w[j] * S[i, j] for i in range(n) for j in range(n))
    return np.array([sum(w[i] * w[j] * S[i, j] for j in range(n)) / total for i in range(n)])


def reference_stressed(S, rho):
    n = S.shape[0]
    return np.array([[S[i, i] if i == j else rho * np.sqrt(S[i, i] * S[j, j]) for j in range(n)] for i in range(n)])


def expect_array(actual, expected, what, kind="closed_form"):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), kind=kind, what=f"{what}{list(index)}")


@check(
    "risk_contributions: the flagship's four shares of risk",
    concept="la.quadratic_forms",
    feedback="Holding i's part of w' Sigma w is w_i times (Sigma w)_i, its weight times its covariance with the "
    "whole portfolio. Divide by w' Sigma w so that the shares add up to one. Weight times own variance leaves "
    "out every covariance and does not add up.",
)
def flagship_contributions(s):
    S = flagship_sigma()
    found = s.call("risk_contributions", W_FLAGSHIP, S)
    expect_array(found, reference_contributions(W_FLAGSHIP, S), "risk_contributions(w, Sigma)")


@check(
    "risk_contributions: a ten-share client account, adding up to one",
    concept="la.covariance_matrix",
    feedback="The same formula for any number of holdings. The shares must add up to exactly one, which they "
    "do because the terms w_i (Sigma w)_i add up to w' Sigma w.",
)
def account_contributions(s):
    w, S = account_sigma()
    found = s.call("risk_contributions", w, S)
    expect_array(found, reference_contributions(w, S), "risk_contributions(weights of ACC0053, Sigma)")
    expect.close(float(np.sum(found)), 1.0, kind="closed_form", what="risk_contributions(...).sum()")


@check(
    "stressed_covariance: every variance kept, every correlation set to rho",
    concept="la.correlation_matrix",
    feedback="Rebuild Sigma = D C D: D holds the volatilities, the square roots of Sigma's diagonal, and C has "
    "ones on its diagonal and rho everywhere else. Entry [i, j] off the diagonal is rho times the two "
    "volatilities; the diagonal is unchanged.",
)
def stressed(s):
    S = flagship_sigma()
    for rho in (0.0, 0.5, 0.8):
        expect_array(s.call("stressed_covariance", S, rho), reference_stressed(S, rho), f"stressed_covariance(Sigma, {rho})")


@check(
    "stressed_covariance refuses rho outside [0, 1] and leaves Sigma alone",
    category="edge",
    concept="la.correlation_matrix",
    feedback="Check rho first and raise `ValueError` when it is below 0 or above 1. Build a new matrix rather "
    "than writing correlations into the one you were given.",
)
def refused(s):
    S = flagship_sigma()
    for rho in (-0.2, 1.5):
        expect.raises(ValueError, s.fn("stressed_covariance"), S, rho, what=f"stressed_covariance(Sigma, {rho})")
    s.expect_no_mutation("stressed_covariance", S, 0.7)


@check(
    "stress_volatilities: the flagship at several stress levels, annualised",
    concept="la.quadratic_forms",
    feedback="For each rho, the volatility is the square root of 252 times w' Sigma_rho w, where Sigma_rho is the "
    "stressed matrix: one number per rho, in the order given.",
)
def table(s):
    S = flagship_sigma()
    rhos = [0.2, 0.6, 0.9]
    expected = [np.sqrt(W_FLAGSHIP @ reference_stressed(S, r) @ W_FLAGSHIP * 252) for r in rhos]
    expect_array(np.asarray(s.call("stress_volatilities", W_FLAGSHIP, S, rhos)), expected, "stress_volatilities(w, Sigma, [0.2, 0.6, 0.9])")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="la.quadratic_forms",
    feedback="A hidden case checks the two ends of the stress on a client account. At rho = 1 every pair moves in "
    "step, and the volatility of a portfolio without short positions is the weighted sum of the holdings' "
    "volatilities; at rho = 0 only each holding's own variance remains. Both are annualised with sqrt(252).",
)
def ends(s):
    w, S = account_sigma()
    sigma = np.sqrt(np.diag(S))
    found = np.asarray(s.call("stress_volatilities", w, S, [1.0, 0.0]), dtype=float)
    expect.true(found.shape == (2,), f"`stress_volatilities(...)` should give two numbers for two stress levels, not {short(found)}.")
    expect.close(float(found[0]), float((w * sigma).sum() * np.sqrt(252)), kind="closed_form", what="stress_volatilities(...)[0]")
    expect.close(float(found[1]), float(np.sqrt(((w * sigma) ** 2).sum() * 252)), kind="closed_form", what="stress_volatilities(...)[1]")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.covariance_matrix",
    feedback="A hidden case gives a holding that moves against the rest, and one with a weight of zero. A "
    "contribution is negative when the holding's covariance with the portfolio is negative, and exactly zero "
    "for a zero weight; the shares still add up to one. Nothing may be clipped or made positive.",
)
def signs(s):
    S = flagship_sigma()
    w = np.array([0.55, 0.0, 0.45, 0.0])
    found = s.call("risk_contributions", w, S)
    expect_array(found, reference_contributions(w, S), "risk_contributions(...)")
    expect.true(float(found[2]) < 0 and float(found[1]) == 0.0, "risk_contributions(...) lost a sign or a zero.")
    found = s.call("risk_contributions", W_FLAGSHIP, S)
    expect.true(float(found[2]) < 0, "risk_contributions(...) should be negative for the bond fund.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.matmul_shapes",
    feedback="A hidden case gives weights as a plain list and a portfolio of a single holding. A single holding "
    "carries all of its own risk, and every stress level leaves its volatility unchanged, because there are "
    "no pairs to correlate.",
)
def single(s):
    S = np.array([[0.0004]])
    expect_array(np.asarray(s.call("risk_contributions", [1.0], S), dtype=float), [1.0], "risk_contributions([1.0], Sigma)")
    found = np.asarray(s.call("stress_volatilities", [1.0], S, [0.0, 1.0]), dtype=float)
    expect_array(found, [0.02 * np.sqrt(252)] * 2, "stress_volatilities([1.0], Sigma, [0.0, 1.0])")
