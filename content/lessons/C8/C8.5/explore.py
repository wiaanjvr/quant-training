# Explore: two shares that have nothing to do with each other. Nothing here is graded.
import numpy as np

rng = np.random.default_rng(20261210)
n = 750
a = np.cumsum(rng.normal(0.0008, 0.015, n))    # one share's log price, relative to its first day
b = np.cumsum(rng.normal(0.0006, 0.012, n))    # another's, drawn independently of the first


def ols_fit(x, y):
    """OLS of y on an intercept and x: (slope, t of the slope, R-squared), classical standard errors."""
    X = np.column_stack([np.ones(len(x)), x])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    se = np.sqrt(resid @ resid / (len(y) - 2) * np.linalg.inv(X.T @ X)[1, 1])
    r2 = 1 - resid @ resid / ((y - y.mean()) ** 2).sum()
    return coef[1], coef[1] / se, r2


def df_t(y):
    """Dickey-Fuller t: regress the change of y on its previous level, with an intercept. 5% critical value -2.86."""
    _, t, _ = ols_fit(y[:-1], np.diff(y))
    return t


def acf(x, k):
    """Sample autocorrelation at lag k."""
    d = x - x.mean()
    return (d[k:] * d[:-k]).sum() / (d * d).sum()


ar1 = np.zeros(n)                               # a series that pulls back towards zero: phi = 0.9
for t in range(1, n):
    ar1[t] = 0.9 * ar1[t - 1] + rng.normal(0, 0.015)

slope, t_stat, r2_levels = ols_fit(b, a)
print(f"levels: slope {slope:.3f}, t {t_stat:.1f}, R-squared {r2_levels:.3f}")
