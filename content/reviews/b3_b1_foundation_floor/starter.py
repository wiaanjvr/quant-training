import numpy as np

rng = np.random.default_rng(20261130)
VALUES = 10_000_000 * np.exp(rng.normal(-0.004, 0.14, (5_000, 10)).sum(axis=1))   # ending values, today's money


def summarise_outcomes(values, floor):
    """Share below the floor, its standard error, and the mean and median of the values."""
    ...
