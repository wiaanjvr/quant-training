import numpy as np

PENHALLOW = ([-0.10, 0.00, 0.06, 0.12, 0.19], [0.10, 0.20, 0.35, 0.25, 0.10])
COBHAM = ([-0.46, -0.15, 0.08, 0.12, 0.16], [0.05, 0.10, 0.30, 0.35, 0.20])


def variance(values, probs):
    """Variance of a discrete random variable."""
    ...


def std_dev(values, probs):
    """Standard deviation of a discrete random variable."""
    ...


def skewness(values, probs):
    """Standardised third central moment."""
    ...


def excess_kurtosis(values, probs):
    """Standardised fourth central moment, less 3."""
    ...
