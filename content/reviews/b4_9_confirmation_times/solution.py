import numpy as np


def median_interval(minutes, n_boot, level, rng):
    """The median and a percentile bootstrap interval for it."""
    x = np.asarray(minutes, dtype=float)
    medians = np.median(x[rng.integers(0, len(x), size=(n_boot, len(x)))], axis=1)
    low, high = np.quantile(medians, [(1 - level) / 2, (1 + level) / 2])
    return float(np.median(x)), float(low), float(high)


trades = [14, 9, 22, 11, 38, 16, 12, 95, 19, 13, 27, 10, 17, 44, 15, 21, 12, 31, 18, 64, 11, 26, 14, 20, 16]
print(median_interval(trades, 5_000, 0.95, np.random.default_rng(20261201)))
