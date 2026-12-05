"""Explore e3's claim: with phi = 0.99 and 750 observations, the Dickey-Fuller test usually fails to reject at 5%."""
import numpy as np
rng = np.random.default_rng(20261223)
rej = 0
for _ in range(4000):
    e = rng.normal(0, 0.015, 750); x = np.zeros(750)
    for t in range(1, 750):
        x[t] = 0.99 * x[t - 1] + e[t]
    lag, dy = x[:-1], np.diff(x)
    lc, dc = lag - lag.mean(), dy - dy.mean()
    g = lc @ dc / (lc @ lc); r = dc - g * lc
    rej += g / np.sqrt(r @ r / (len(dy) - 2) / (lc @ lc)) < -2.86
print("rejection rate", rej / 4000)
