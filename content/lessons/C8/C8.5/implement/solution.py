import numpy as np
import pandas as pd


def _slope_t(x, y):
    """OLS of y on an intercept and x: the slope and its classical t-statistic."""
    X = np.column_stack([np.ones(len(x)), x])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    s2 = resid @ resid / (len(y) - 2)
    se = np.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    return coef[1], coef[1] / se


def dickey_fuller(y):
    """Dickey-Fuller regression with a constant: the change of y on its previous level."""
    y = np.array(y, dtype=float)
    if len(y) < 10:
        raise ValueError("the Dickey-Fuller regression needs at least 10 values")
    gamma, t = _slope_t(y[:-1], np.diff(y))
    return {"gamma": float(gamma), "t": float(t), "n": len(y) - 1}


def autocorrelation(x, lag):
    """Sample autocorrelation at `lag`: cross-products about the full-sample mean over the total sum of squares."""
    x = np.array(x, dtype=float)
    if not 1 <= lag < len(x):
        raise ValueError(f"lag must be from 1 to {len(x) - 1}")
    d = x - x.mean()
    return float((d[lag:] * d[:-lag]).sum() / (d * d).sum())


def spurious_rate(n, trials, rng):
    """Share of pairs of independent random walks whose regression slope has |t| > 1.96."""
    hits = 0
    for _ in range(trials):
        a = np.cumsum(rng.standard_normal(n))
        b = np.cumsum(rng.standard_normal(n))
        _, t = _slope_t(b, a)
        hits += abs(t) > 1.96
    return hits / trials


index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
log_level = np.log(index)
log_return = log_level.diff().dropna()

print(f"Dickey-Fuller t: log level {dickey_fuller(log_level)['t']:.2f}, log returns {dickey_fuller(log_return)['t']:.2f}"
      " (5% critical value -2.86)")
print(f"Lag-1 autocorrelation: log level {autocorrelation(log_level, 1):.3f}, log returns {autocorrelation(log_return, 1):.3f}")
rng = np.random.default_rng(20261211)
print(f"Unrelated random walks of 100 days that look significant at 5%: {spurious_rate(100, 2000, rng):.3f}")
