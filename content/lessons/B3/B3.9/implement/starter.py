import numpy as np
import pandas as pd
from scipy import stats


def excess_returns(record):
    """The fund's return less the benchmark's, indexed by month."""
    ...


def standard_error(x):
    """Standard error of the mean."""
    ...


def prob_mean_at_least(threshold, mu, sigma, n):
    """P(average of n months >= threshold), by the normal approximation."""
    ...


def months_needed(mu, sigma, k):
    """Smallest number of months for which mu is at least k standard errors above zero."""
    ...


def sample_means(draw, n, samples, rng):
    """samples averages of n draws each, from one call draw((samples, n), rng)."""
    ...
