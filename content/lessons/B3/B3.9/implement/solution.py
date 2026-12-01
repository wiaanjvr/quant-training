import math

import numpy as np
import pandas as pd
from scipy import stats


def excess_returns(record):
    """The fund's return less the benchmark's, indexed by month."""
    return (record["fund_return"] - record["benchmark_return"]).set_axis(record["month"])


def standard_error(x):
    """Standard error of the mean: the sample standard deviation over sqrt(n)."""
    x = np.asarray(x, dtype=float)
    return float(x.std(ddof=1) / np.sqrt(len(x)))


def prob_mean_at_least(threshold, mu, sigma, n):
    """P(average >= threshold) when the average is approximately N(mu, sigma^2 / n)."""
    return float(stats.norm.sf((threshold - mu) / (sigma / math.sqrt(n))))


def months_needed(mu, sigma, k):
    """Smallest n with mu >= k sigma / sqrt(n)."""
    if mu <= 0:
        raise ValueError("an average edge must be positive to be detected")
    n = max(1, math.ceil((k * sigma / mu) ** 2))
    while n > 1 and k * sigma / math.sqrt(n - 1) <= mu:
        n -= 1
    while k * sigma / math.sqrt(n) > mu:
        n += 1
    return n


def sample_means(draw, n, samples, rng):
    """The sampling distribution of the mean by simulation: one (samples, n) draw, averaged along each row."""
    return np.asarray(draw((samples, n), rng), dtype=float).mean(axis=1)


excess = excess_returns(pd.read_csv("oriel_record.csv"))
mean, se = excess.mean(), standard_error(excess)
print(f"Average {mean:.5f} a month, standard error {se:.5f}: {mean / se:.2f} standard errors")
print(f"A manager with no skill does as well with probability {prob_mean_at_least(mean, 0.0, excess.std(), len(excess)):.3f}")
print(f"Months for two standard errors: {months_needed(mean, excess.std(), 2)}")
means = sample_means(lambda size, rng: rng.exponential(1.0, size), 36, 20_000, np.random.default_rng(20261201))
print(f"36 exponential draws: the means have sd {means.std(ddof=1):.4f}; the theorem says {1 / 6:.4f}")
