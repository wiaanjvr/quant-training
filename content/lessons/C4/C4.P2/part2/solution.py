import numpy as np
import pandas as pd
from scipy import stats


def exposures(excess_returns, factors, periods_per_year, lags):
    """Alpha and loadings on all factors at once, with Newey-West (lags > 0) or White (lags = 0) standard errors."""
    data = pd.concat([excess_returns.rename("__y__"), factors], axis=1).dropna()
    y = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    n, k = X.shape
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    residuals = y - X @ coef
    scores = X * residuals[:, None]
    meat = scores.T @ scores
    for lag in range(1, lags + 1):
        cross = scores[lag:].T @ scores[:-lag]
        meat += (1 - lag / (lags + 1)) * (cross + cross.T)
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ meat @ inv))
    t = coef / se
    names = list(data.columns)
    return {"alpha": periods_per_year * coef[0], "alpha_se": periods_per_year * se[0], "alpha_t": t[0],
            "alpha_p": 2 * stats.t.sf(abs(t[0]), n - k), "betas": dict(zip(names, coef[1:])),
            "beta_t": dict(zip(names, t[1:])), "r2": 1 - residuals @ residuals / ((y - y.mean()) ** 2).sum(),
            "residual_vol": np.sqrt(residuals @ residuals / (n - k) * periods_per_year), "n": n}


def rolling_exposures(excess_returns, factors, window):
    """Each factor's loading over the `window` periods ending at each date (classical OLS, all factors together)."""
    data = pd.concat([excess_returns.rename("__y__"), factors], axis=1).dropna()
    y = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    rows = [np.linalg.lstsq(X[end - window:end], y[end - window:end], rcond=None)[0][1:] for end in range(window, len(y) + 1)]
    return pd.DataFrame(rows, index=data.index[window - 1:], columns=data.columns)


def holm(p_values, alpha=0.05):
    """Holm's step-down procedure at family-wise level alpha: True where the hypothesis is rejected, in the given order."""
    p = pd.Series(p_values, dtype=float)
    reject = pd.Series(False, index=p.index)
    for k, label in enumerate(p.sort_values(kind="mergesort").index):
        if p[label] > alpha / (len(p) - k):
            break
        reject[label] = True
    return reject


factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
fund = pd.read_csv("wrenfield_returns.csv", parse_dates=["date"]).set_index("date")["return"]
strategies = pd.read_csv("strategies_returns.csv", parse_dates=["date"]).pivot(index="date", columns="strategy", values="return")
books = pd.concat([fund.rename("Wrenfield Smaller Companies Fund"), strategies], axis=1).sub(factors["RF"], axis=0)
assets = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")
models = pd.read_csv("model_portfolios_daily.csv", parse_dates=["date"]).set_index("date")

six = ["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL"]
for name in books:
    fit = exposures(books[name], factors[six], 12, 3)
    print(f"{name}: alpha {fit['alpha']:+.4f} (t {fit['alpha_t']:+.2f}), "
          + ", ".join(f"{k} {v:+.2f}" for k, v in fit["betas"].items()) + f", R-squared {fit['r2']:.3f}")
for name in models:
    fit = exposures(models[name] - assets["RF"], assets[["EQUITY", "BOND", "GOLD"]], 252, 0)
    print(f"{name}: alpha {fit['alpha']:+.4f} (t {fit['alpha_t']:+.2f}), "
          + ", ".join(f"{k} {v:+.3f}" for k, v in fit["betas"].items()) + f", R-squared {fit['r2']:.4f}")

