import numpy as np


def mc_standard_error(draws):
    """Standard deviation over the square root of the effective sample size."""
    x = np.asarray(draws, dtype=float)
    d = x - x.mean()
    total = 0.0
    for lag in range(1, len(x)):
        rho = (d[:-lag] @ d[lag:]) / (d @ d)
        if rho <= 0:
            break
        total += rho
    ess = len(x) / (1 + 2 * total)
    return float(np.std(x, ddof=1) / np.sqrt(ess))


rng = np.random.default_rng(20261289)
chain = np.zeros(30_000)
for t in range(1, 30_000):
    chain[t] = 0.95 * chain[t - 1] + rng.standard_normal()
print(mc_standard_error(chain), chain.std(ddof=1) / np.sqrt(30_000))
