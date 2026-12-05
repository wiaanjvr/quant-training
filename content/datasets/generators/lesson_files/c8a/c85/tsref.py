"""Reference time-series statistics for C8.5 (c8_definitions.md section 6), written independently of the lesson's
solutions: closed forms and explicit sums."""
import numpy as np


def ols(X, y):
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX = X.T @ X
    b = np.linalg.solve(XtX, X.T @ y)
    e = y - X @ b
    n, k = X.shape
    s2 = e @ e / (n - k)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(XtX)))
    tss = ((y - y.mean()) ** 2).sum()
    return b, se, e, 1 - (e @ e) / tss


def dickey_fuller(y, constant=True):
    """Delta y_t = a + gamma y_{t-1} + e_t; classical t of gamma."""
    y = np.asarray(y, float)
    dy, lag = y[1:] - y[:-1], y[:-1]
    X = np.column_stack([np.ones(len(lag)), lag]) if constant else lag[:, None]
    b, se, _, _ = ols(X, dy)
    return b[-1], b[-1] / se[-1]


def acf(x, k):
    x = np.asarray(x, float)
    d = x - x.mean()
    return float(np.sum(d[k:] * d[:-k]) / np.sum(d * d))


def engle_granger(logy, logx):
    b, se, u, r2 = ols(np.column_stack([np.ones(len(logx)), logx]), logy)
    g, t = dickey_fuller(u, constant=False)
    return dict(intercept=b[0], slope=b[1], t=t, r2=r2, slope_t=b[1] / se[1], resid=u)


def spurious_t(rng, n):
    a = np.cumsum(rng.standard_normal(n)); b = np.cumsum(rng.standard_normal(n))
    b_, se, _, _ = ols(np.column_stack([np.ones(n), b]), a)
    return b_[1] / se[1]
