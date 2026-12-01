import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_f = pd.read_csv("fund_prices.csv", parse_dates=["date"])
_h = _f[_f["fund_id"] == "HAEF"].set_index("date")["nav"].pct_change()
_m = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
_both = pd.concat([_h, _m], axis=1).dropna()
HAEF, MARKET = _both.iloc[:, 0].to_numpy(), _both.iloc[:, 1].to_numpy()
KEYS = {"coef", "se", "t", "p", "r2", "residuals"}


def reference(X, y):
    """An independent route: the QR decomposition, never the normal equations or lstsq."""
    X, y = np.asarray(X, dtype=float), np.asarray(y, dtype=float)
    n, k = X.shape
    q, r = np.linalg.qr(X)
    coef = np.linalg.solve(r, q.T @ y)
    resid = y - X @ coef
    r_inv = np.linalg.inv(r)
    se = np.sqrt(resid @ resid / (n - k) * np.sum(r_inv**2, axis=1))
    t = coef / se
    return {"coef": coef, "se": se, "t": t, "p": 2 * stats.t.sf(np.abs(t), n - k),
            "r2": 1 - resid @ resid / ((y - y.mean()) ** 2).sum(), "residuals": resid}


def wrong_df(X, y):
    out = reference(X, y)
    n, k = np.asarray(X).shape
    out["se"] = out["se"] * np.sqrt((n - k) / n)
    out["t"] = out["coef"] / out["se"]
    out["p"] = 2 * stats.t.sf(np.abs(out["t"]), n - k)
    return out


def wrong_r2(X, y):
    out = reference(X, y)
    y = np.asarray(y, dtype=float)
    out["r2"] = 1 - out["residuals"] @ out["residuals"] / (y @ y)
    return out


def fit(s, X, y, label):
    got = s.call("ols", X, y)
    expect.true(isinstance(got, dict) and KEYS <= set(got),
                f"`ols({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    return got


def compare(got, ref, label, keys=("coef", "se", "t", "p")):
    for key in keys:
        values = np.asarray(got[key], dtype=float).ravel()
        expect.true(values.shape == ref[key].shape, f'`ols({label})["{key}"]` should hold {len(ref[key])} values, but it holds {short(got[key])}.')
        for i, (a, b) in enumerate(zip(values, ref[key])):
            expect.close(a, b, kind="numerical", what=f'ols({label})["{key}"][{i}]')
    expect.close(got["r2"], ref["r2"], kind="closed_form", what=f'ols({label})["r2"]')


X_SMALL = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]
Y_SMALL = [3.1, 3.9, 5.2, 5.8, 7.4, 7.9, 9.3, 9.8]


@check("One regressor agrees with scipy.stats.linregress", concept="stat.ols",
       feedback="Put a column of ones beside x so that the model has an intercept, fit by least squares, and take the "
       "standard errors from the diagonal of the residual variance times (X'X)^-1, on n - k degrees of freedom.")
def simple(s):
    X = np.column_stack([np.ones(8), X_SMALL])
    got = fit(s, X, Y_SMALL, "column of ones and x, y")
    ref = stats.linregress(X_SMALL, Y_SMALL)
    expect.close(got["coef"][0], ref.intercept, kind="numerical", what='ols(...)["coef"][0]')
    expect.close(got["coef"][1], ref.slope, kind="numerical", what='ols(...)["coef"][1]')
    expect.close(got["se"][0], ref.intercept_stderr, kind="numerical", what='ols(...)["se"][0]')
    expect.close(got["se"][1], ref.stderr, kind="numerical", what='ols(...)["se"][1]')
    expect.close(got["p"][1], ref.pvalue, kind="numerical", what='ols(...)["p"][1]')
    expect.close(got["r2"], ref.rvalue**2, kind="numerical", what='ols(...)["r2"]')


@check("Several regressors at once", concept="stat.coefficient_inference",
       feedback="With k columns, every coefficient comes from the same least-squares solution, the residual variance "
       "is RSS / (n - k), and each standard error is the square root of a diagonal entry of that variance times (X'X)^-1.")
def multiple(s):
    rng = np.random.default_rng(20261271)
    Z = rng.normal(0, 0.01, (120, 3))
    Z[:, 1] += 0.6 * Z[:, 0]
    X = np.column_stack([np.ones(120), Z])
    y = 0.0004 + Z @ np.array([0.9, -0.3, 0.2]) + rng.normal(0, 0.006, 120)
    got = fit(s, X, y, "intercept and three regressors")
    compare(got, reference(X, y), "intercept and three regressors")
    expect.true(np.allclose(np.asarray(got["residuals"], dtype=float), reference(X, y)["residuals"], atol=1e-12),
                '`ols(...)["residuals"]` should be y minus the fitted values X @ coef.')


@check("Halberd on the index", concept="stat.ols",
       feedback="Daily simple returns of Halberd's NAV and of the index on the dates both have: a beta of about 1.05.")
def halberd(s):
    X = np.column_stack([np.ones(len(MARKET)), MARKET])
    compare(fit(s, X, HAEF, "halberd's market model"), reference(X, HAEF), "halberd's market model")


@check("A model without an intercept", category="edge", concept="stat.coefficient_inference",
       feedback="When X has no column of ones, k is the number of columns X does have, and R-squared is still measured "
       "against the deviations of y from its mean, as the brief defines it.")
def no_intercept(s):
    X = np.column_stack([X_SMALL])
    compare(fit(s, X, Y_SMALL, "x alone, y"), reference(X, Y_SMALL), "x alone, y")


@check("Tiny p-values stay accurate", category="numerical", concept="stat.t_tests",
       feedback="`1 - stats.t.cdf(t, df)` rounds to 0 once the tail is smaller than about 1e-16. `stats.t.sf` computes "
       "the tail directly and stays accurate.")
def tiny_p(s):
    X = np.column_stack([np.ones(40), MARKET[:40]])
    got = fit(s, X, HAEF[:40], "halberd's first 40 days")
    want = reference(X, HAEF[:40])["p"][1]
    expect.true(0 < want < 1e-17, "internal: the reference p-value should be tiny but representable")
    expect.close(got["p"][1], want, rel=1e-6, tol=0, what='ols(halberd\'s first 40 days)["p"][1]')


@check("Lists are accepted and nothing is changed", category="quality", concept="stat.ols",
       feedback="Convert inputs into new float arrays and work on those; never centre or overwrite the caller's data.")
def no_mutation(s):
    X = [[1.0, v] for v in X_SMALL]
    fit(s, X, list(Y_SMALL), "lists")
    s.expect_no_mutation("ols", np.column_stack([np.ones(8), X_SMALL]), np.array(Y_SMALL))


@check("Your tests pass on a correct ols", concept="se.unit_tests",
       feedback="Each test function's assertions must hold for a correct implementation. Work the expected values out "
       "by hand, or take them from `scipy.stats.linregress`, rather than from your own function's output.")
def tests_sound(s):
    tests = s.tests()
    expect.true(len(tests) >= 2, f"Write at least two `test_` functions; I found {len(tests)}.")
    failed = [(name, message) for name, ok, message in s.run_tests({"ols": reference}) if not ok]
    expect.true(not failed, f"`{failed[0][0]}` fails against a correct `ols` ({failed[0][1]})." if failed else "")


@check("Your tests catch standard errors on the wrong degrees of freedom", concept="se.unit_tests",
       feedback="Assert on a standard error, compared with a value worked out independently, on a sample small enough "
       "that dividing the residual sum of squares by n rather than n - k makes a visible difference.")
def catches_df(s):
    s.expect_tests_catch("ols", wrong_df, "divides the residual sum of squares by n instead of n - k")


@check("Your tests catch an R-squared that ignores the mean", concept="se.unit_tests",
       feedback="Assert on R-squared for data whose mean is far from zero: there, 1 - RSS / sum(y^2) and the correct "
       "1 - RSS / sum((y - mean)^2) disagree.")
def catches_r2(s):
    s.expect_tests_catch("ols", wrong_r2, "computes R-squared from sum(y^2) instead of the deviations from the mean")
