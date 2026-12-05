import numpy as np


def tail_beyond(threshold, n, rng):
    """P(Z > threshold) by importance sampling from N(threshold, 1), with its standard error."""
    z = rng.standard_normal(n) + threshold
    values = (z > threshold) * np.exp(-threshold * z + threshold**2 / 2)
    return float(values.mean()), float(values.std(ddof=1) / np.sqrt(n))


print(tail_beyond(4.5, 100_000, np.random.default_rng(20261231)))
