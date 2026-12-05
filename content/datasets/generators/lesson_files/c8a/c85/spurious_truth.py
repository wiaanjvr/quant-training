"""The true share of |t| > 1.96 for the slope of one independent Gaussian random walk regressed on another (with an
intercept), by brute force: 400,000 pairs per n, vectorised. Monte Carlo standard error about 0.0006."""
import numpy as np


def rate(n, trials, rng, chunk=20000):
    hits = 0
    for start in range(0, trials, chunk):
        m = min(chunk, trials - start)
        a = np.cumsum(rng.standard_normal((m, n)), axis=1)
        b = np.cumsum(rng.standard_normal((m, n)), axis=1)
        ac = a - a.mean(1, keepdims=True); bc = b - b.mean(1, keepdims=True)
        sxx = (bc * bc).sum(1); slope = (ac * bc).sum(1) / sxx
        resid = ac - slope[:, None] * bc
        se = np.sqrt((resid * resid).sum(1) / (n - 2) / sxx)
        hits += int((np.abs(slope / se) > 1.96).sum())
    return hits / trials


rng = np.random.default_rng(20261209)
for n in (10, 50, 100, 400):
    print(n, rate(n, 400_000, rng))
