import numpy as np
import pandas as pd
from scipy import stats


def ols(X, y):
    """Least-squares fit of y on the columns of X, with classical standard errors on n - k degrees of freedom."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    n, k = X.shape
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    residuals = y - X @ coef
    s2 = residuals @ residuals / (n - k)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    t = coef / se
    p = 2 * stats.t.sf(np.abs(t), n - k)
    r2 = 1 - residuals @ residuals / ((y - y.mean()) ** 2).sum()
    return {"coef": coef, "se": se, "t": t, "p": p, "r2": float(r2), "residuals": residuals}


def test_against_linregress():
    x = np.array([0.0, 1.0, 2.0, 3.0, 4.0])
    y = np.array([10.2, 11.9, 14.1, 15.8, 18.3])
    fit = ols(np.column_stack([np.ones(5), x]), y)
    ref = stats.linregress(x, y)
    assert np.allclose(fit["coef"], [ref.intercept, ref.slope])
    assert np.allclose(fit["se"], [ref.intercept_stderr, ref.stderr])
    assert np.isclose(fit["r2"], ref.rvalue**2)
    assert np.isclose(fit["p"][1], ref.pvalue)


def test_exact_line():
    x = np.array([1.0, 2.0, 4.0, 7.0])
    fit = ols(np.column_stack([np.ones(4), x]), 5.0 + 0.5 * x)
    assert np.allclose(fit["coef"], [5.0, 0.5])
    assert np.allclose(fit["residuals"], 0.0)
    assert np.isclose(fit["r2"], 1.0)


def test_by_hand():
    # x = 0, 1, 2, 3 and y = 1, 2, 2, 5: slope 6/5, intercept 0.7, RSS 1.8 on 2 degrees of freedom
    x = np.array([0.0, 1.0, 2.0, 3.0])
    fit = ols(np.column_stack([np.ones(4), x]), [1.0, 2.0, 2.0, 5.0])
    assert np.allclose(fit["coef"], [0.7, 1.2])
    assert np.isclose(fit["se"][1], np.sqrt(1.8 / 2 / 5))
    assert np.isclose(fit["r2"], 1 - 1.8 / 9.0)


funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
haef = funds[funds["fund_id"] == "HAEF"].set_index("date")["nav"].pct_change()
market = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
both = pd.concat([haef, market], axis=1, keys=["haef", "market"]).dropna()

fit = ols(np.column_stack([np.ones(len(both)), both["market"]]), both["haef"])
print(f"Halberd: a = {252 * fit['coef'][0]:.4f} a year (se {252 * fit['se'][0]:.4f}), "
      f"beta = {fit['coef'][1]:.3f} (se {fit['se'][1]:.3f}), R-squared = {fit['r2']:.3f}")
