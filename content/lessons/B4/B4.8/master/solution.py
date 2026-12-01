import numpy as np
import pandas as pd
from scipy import stats


def robust_regression(y, X, lags):
    """OLS coefficients with Newey-West (Bartlett) standard errors, t-statistics and two-sided p-values."""
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    n, k = X.shape
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    Xe = X * (y - X @ coef)[:, None]
    S = Xe.T @ Xe
    for lag in range(1, lags + 1):
        G = Xe[lag:].T @ Xe[:-lag]
        S += (1 - lag / (lags + 1)) * (G + G.T)
    bread = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(bread @ S @ bread))
    t = coef / se
    return {"coef": coef, "se": se, "t": t, "p": 2 * stats.t.sf(np.abs(t), n - k)}


def classical_t(y, X):
    """The slope's t-statistic with the classical standard error."""
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    resid = y - X @ coef
    se = np.sqrt(np.diag(resid @ resid / (len(y) - X.shape[1]) * np.linalg.inv(X.T @ X)))
    return coef[1] / se[1]


level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
data = pd.DataFrame({"y": level.shift(-21) / level - 1, "x": level / level.shift(63) - 1}).dropna()
y = data["y"].to_numpy()
X = np.column_stack([np.ones(len(data)), data["x"].to_numpy()])

fit = robust_regression(y, X, 21)
resid = y - X @ fit["coef"]
FINDINGS = {
    "slope": float(fit["coef"][1]),
    "t_classical": float(classical_t(y, X)),
    "t_robust": float(fit["t"][1]),
    "residual_autocorrelation": float(np.corrcoef(resid[1:], resid[:-1])[0, 1]),
    "t_non_overlapping": float(classical_t(y[::21], X[::21])),
    "significant": bool(fit["p"][1] < 0.05),
    "caveat": "Three years of one index hold only about 34 separate months and one market cycle; a slope chosen after "
              "trying several windows, and measured in the past, is not evidence that the next quarter will reverse.",
}
print(FINDINGS)
