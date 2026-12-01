import math

import numpy as np
import pandas as pd
from scipy import signal

from qcheck import check, expect, short

_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_data = pd.DataFrame({"y": _level.shift(-21) / _level - 1, "x": _level / _level.shift(63) - 1}).dropna()
Y = _data["y"].to_numpy()
X = np.column_stack([np.ones(len(_data)), _data["x"].to_numpy()])
TRIALS, ALPHA, LIMIT = 1500, 0.05, 0.10
FIELDS = {"slope": "number", "t_classical": "number", "t_robust": "number", "residual_autocorrelation": "number",
          "t_non_overlapping": "number", "significant": "bool", "caveat": "text"}


def ols(y, X):
    q, r = np.linalg.qr(X)
    coef = np.linalg.solve(r, q.T @ y)
    e = y - X @ coef
    r_inv = np.linalg.inv(r)
    se = np.sqrt(e @ e / (len(y) - X.shape[1]) * np.sum(r_inv**2, axis=1))
    return coef, se, e


def ar_matrix(rng, trials, n, phi, burn=100):
    """Rows of AR(1) series with unit variance: correlated over time, as overlapping or smoothed data are."""
    z = rng.normal(size=(trials, n + burn))
    return signal.lfilter([1.0], [1.0, -phi], z, axis=1)[:, burn:] * math.sqrt(1 - phi**2)


def result(s, y, X, lags, label):
    got = s.call("robust_regression", y, X, lags)
    k = np.asarray(X).shape[1]
    ok = isinstance(got, dict) and all(key in got for key in ("coef", "se", "t", "p"))
    expect.true(ok, f"`robust_regression({label})` should return a dict with \"coef\", \"se\", \"t\" and \"p\", but it returned {short(got)}.")
    for key in ("coef", "se", "t", "p"):
        values = np.asarray(got[key], dtype=float).ravel()
        expect.true(values.shape == (k,), f'`robust_regression({label})["{key}"]` should hold {k} values, but it holds {short(got[key])}.')
    return {key: np.asarray(got[key], dtype=float).ravel() for key in ("coef", "se", "t", "p")}


def rejection_rate(s, ys, Xs, lags, column, label):
    fn = s.fn("robust_regression")
    hits = 0
    for i in range(len(ys)):
        try:
            p = np.asarray(fn(ys[i], Xs[i], lags)["p"], dtype=float).ravel()[column]
        except Exception as exc:  # noqa: BLE001
            expect.true(False, f"`robust_regression` raised {type(exc).__name__} on a simulated data set ({label}): {exc}")
        hits += p < ALPHA
    return hits / len(ys)


def at_most(rate, label):
    expect.true(rate <= LIMIT, f"{label}: a regressor with no effect came out significant at 5% in {rate:.1%} of "
                f"{TRIALS:,} simulated data sets, more than the one in ten allowed.")


@check("Research's regression: OLS coefficients, and a robust t far smaller than the classical one",
       concept="stat.autocorrelated_errors",
       feedback="Keep the least-squares coefficients and replace only their standard errors. With 21-day returns that "
       "overlap by twenty days, the standard errors must allow for errors correlated over at least twenty lags.")
def research(s):
    got = result(s, Y, X, 21, "y, X, 21")
    coef, _, _ = ols(Y, X)
    for i in range(2):
        expect.close(got["coef"][i], coef[i], kind="numerical", what=f'robust_regression(y, X, 21)["coef"][{i}]')
    expect.true(-1.9 <= got["t"][1] <= -1.0 and got["p"][1] > ALPHA,
                f"`robust_regression(y, X, 21)` gives the slope t = {got['t'][1]:.2f} and p = {got['p'][1]:.3f}; standard "
                "errors that allow for 21 days of overlap give t of roughly -1.5, not significant.")


@check("Unequal spreads, no autocorrelation: no more than one false positive in ten", concept="stat.heteroscedasticity",
       feedback="When the errors are larger exactly where the regressor is far from its mean, the classical standard "
       "error is too small and the test finds effects that are not there. Use each observation's own squared residual "
       "in the middle of the sandwich.")
def hetero(s):
    rng = np.random.default_rng(20261287)
    x = rng.standard_t(5, (TRIALS, 300)) / math.sqrt(5 / 3)
    ys = 0.1 + np.abs(x) * rng.normal(size=(TRIALS, 300))
    Xs = np.stack([np.column_stack([np.ones(300), row]) for row in x])
    at_most(rejection_rate(s, ys, Xs, 0, 1, "unequal spreads, lags 0"), "Unequal spreads with lags=0")


@check("FINDINGS: the classical t, the robust t and the overlap", concept="stat.assumption_checks",
       feedback="Build x and y from index.csv as the brief defines them. The robust t must be your own function's with 21 "
       "lags; the non-overlapping sample is the first row and every 21st after it, fitted classically.")
def findings(s):
    found = s.findings(FIELDS)
    coef, se, e = ols(Y, X)
    c2, s2, _ = ols(Y[::21], X[::21])
    expect.close(found["slope"], coef[1], kind="numerical", what='FINDINGS["slope"]')
    expect.close(found["t_classical"], coef[1] / se[1], kind="numerical", what='FINDINGS["t_classical"]')
    expect.close(found["residual_autocorrelation"], np.corrcoef(e[1:], e[:-1])[0, 1], tol=1e-6, what='FINDINGS["residual_autocorrelation"]')
    expect.close(found["t_non_overlapping"], c2[1] / s2[1], kind="numerical", what='FINDINGS["t_non_overlapping"]')
    mine = result(s, Y, X, 21, "y, X, 21")["t"][1]
    expect.close(found["t_robust"], mine, kind="numerical", what='FINDINGS["t_robust"] (your function with 21 lags)')


@check("The conclusion follows from the evidence", concept="stat.autocorrelated_errors",
       feedback="Neither the robust test nor the non-overlapping one rejects at 5%: the classical t-statistic's apparent "
       "evidence came from counting overlapping days as independent.")
def conclusion(s):
    found = s.findings(FIELDS)
    expect.true(not bool(found["significant"]), '`FINDINGS["significant"]`: does the robust test reject at 5%? Does the non-overlapping one?')


@check("Nothing passed in is changed; lists are accepted", category="quality", concept="stat.coefficient_inference",
       feedback="Convert into new float arrays; never scale the rows of the caller's X by the residuals in place.")
def no_mutation(s):
    s.expect_no_mutation("robust_regression", Y[:200].copy(), X[:200].copy(), 5)
    result(s, Y[:200].tolist(), X[:200].tolist(), 5, "lists")


@check("Hidden check", hidden=True, category="numerical", concept="stat.autocorrelated_errors",
       feedback="A hidden case simulates a regressor and errors that are both correlated over time, with the errors' "
       "spread changing too. Your test found effects that were not there far more often than one time in ten: its "
       "standard errors do not allow for errors correlated across neighbouring periods, up to `lags` apart, or do not "
       "count both orders of each pair of periods.")
def autocorrelated(s):
    rng = np.random.default_rng(20261288)
    x = ar_matrix(rng, TRIALS, 1000, 0.6)
    ys = 0.1 + ar_matrix(rng, TRIALS, 1000, 0.6) * np.where(np.abs(x) > 1, 1.8, 0.8)
    Xs = np.stack([np.column_stack([np.ones(1000), row]) for row in x])
    at_most(rejection_rate(s, ys, Xs, 8, 1, "autocorrelated, lags 8"), "Correlated errors with lags=8")


@check("Hidden check", hidden=True, category="numerical", concept="stat.assumption_checks",
       feedback="A hidden case has two related regressors, only the first of which matters, with correlated, unequal "
       "errors. The second came out significant too often: every coefficient's standard error must come from the full "
       "robust covariance matrix, with all the regressors fitted together.")
def two_regressors(s):
    rng = np.random.default_rng(20261289)
    x1 = ar_matrix(rng, TRIALS, 1000, 0.6)
    x2 = 0.5 * x1 + ar_matrix(rng, TRIALS, 1000, 0.6)
    ys = 0.1 + 0.8 * x1 + ar_matrix(rng, TRIALS, 1000, 0.6) * np.where(np.abs(x2) > 1, 1.8, 0.8)
    Xs = np.stack([np.column_stack([np.ones(1000), a, b]) for a, b in zip(x1, x2)])
    at_most(rejection_rate(s, ys, Xs, 8, 2, "two regressors, lags 8"), "The second of two regressors")


@check("Hidden check", hidden=True, category="numerical", concept="stat.coefficient_inference",
       feedback="A hidden case plants a large effect, positive in one set of simulations and negative in another. Your "
       "test missed it too often: a robust standard error should be honest, not so large that real effects disappear, "
       "and a two-sided test must find an effect in either direction.")
def power(s):
    for slope, seed in ((0.3, 20261290), (-0.3, 20261291)):
        rng = np.random.default_rng(seed)
        x = ar_matrix(rng, 600, 1000, 0.6)
        ys = 0.1 + slope * x + ar_matrix(rng, 600, 1000, 0.6) * np.where(np.abs(x) > 1, 1.8, 0.8)
        Xs = np.stack([np.column_stack([np.ones(1000), row]) for row in x])
        rate = rejection_rate(s, ys, Xs, 8, 1, f"a slope of {slope}")
        expect.true(rate >= 0.75, f"With a true slope of {slope:+.1f}, the test found it in only {rate:.0%} of simulated data sets.")
