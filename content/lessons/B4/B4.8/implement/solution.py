import numpy as np
import pandas as pd


def _r2(X, y):
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    resid = y - X @ coef
    return 1 - resid @ resid / ((y - y.mean()) ** 2).sum()


def vif(F):
    """Variance inflation factor of each column of F against the others, with an intercept."""
    F = np.asarray(F, dtype=float)
    n, columns = F.shape
    out = np.empty(columns)
    for j in range(columns):
        others = np.column_stack([np.ones(n), np.delete(F, j, axis=1)])
        out[j] = 1 / (1 - _r2(others, F[:, j]))
    return out


def newey_west_se(X, y, lags):
    """Newey-West (Bartlett weights, no small-sample factor) standard errors of the OLS coefficients."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    Xe = X * (y - X @ coef)[:, None]
    S = Xe.T @ Xe
    for lag in range(1, lags + 1):
        G = Xe[lag:].T @ Xe[:-lag]
        S += (1 - lag / (lags + 1)) * (G + G.T)
    bread = np.linalg.inv(X.T @ X)
    return np.sqrt(np.diag(bread @ S @ bread))


def white_se(X, y):
    """White's heteroscedasticity-robust (HC0) standard errors: Newey-West with no lags."""
    return newey_west_se(X, y, 0)


prices = pd.read_csv("prices.csv", parse_dates=["date"])
stc = prices[prices["ticker"] == "STC"].set_index("date")["close"].pct_change()
market = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
pair = pd.concat([stc, market], axis=1).dropna()
y = pair.iloc[:, 0].to_numpy()
X = np.column_stack([np.ones(len(pair)), pair.iloc[:, 1].to_numpy()])

coef = np.linalg.lstsq(X, y, rcond=None)[0]
resid = y - X @ coef
classical = np.sqrt(np.diag(resid @ resid / (len(y) - 2) * np.linalg.inv(X.T @ X)))
print(f"STC beta {coef[1]:.3f}: classical se {classical[1]:.4f}, White {white_se(X, y)[1]:.4f}, "
      f"Newey-West (5) {newey_west_se(X, y, 5)[1]:.4f}")
