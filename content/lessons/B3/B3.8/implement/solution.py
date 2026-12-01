import math

import numpy as np

from advisers_model import simulate_success


def success_rate(successes):
    """Share of successful paths: the mean of 0-or-1 indicators."""
    return float(np.mean(np.asarray(successes, dtype=float)))


def standard_error(rate, n):
    """Standard error of a success rate from n independent paths: sqrt(p(1 - p) / n)."""
    if n < 1 or not 0 <= rate <= 1:
        raise ValueError("need at least one path and a rate between 0 and 1")
    return math.sqrt(rate * (1 - rate) / n)


def runs_apart(rate_1, n_1, rate_2, n_2):
    """The gap between two independent runs, in standard errors of their difference (variances add)."""
    se_1, se_2 = standard_error(rate_1, n_1), standard_error(rate_2, n_2)
    return abs(rate_1 - rate_2) / math.sqrt(se_1**2 + se_2**2)


def paths_needed(rate, target_se):
    """Smallest n with standard_error(rate, n) <= target_se."""
    n = max(1, math.ceil(rate * (1 - rate) / target_se**2))
    while n > 1 and standard_error(rate, n - 1) <= target_se:
        n -= 1
    while standard_error(rate, n) > target_se:
        n += 1
    return n


def running_rate(successes):
    """Success rate after 1, 2, ..., n paths: the law of large numbers, path by path."""
    hits = np.asarray(successes, dtype=float)
    return np.cumsum(hits) / np.arange(1, len(hits) + 1)


def estimate(n, rng):
    """(rate, standard error) from one run of the advisers' model with n paths."""
    rate = success_rate(simulate_success(n, rng))
    return rate, standard_error(rate, n)


print(f"Camille's runs are {runs_apart(0.81, 400, 0.86, 400):.2f} standard errors apart")
rate, se = estimate(20_000, np.random.default_rng(20261201))
print(f"20,000 paths: {rate:.2%}, standard error {se:.2%}")
print(f"Paths needed for a standard error of 0.005: {paths_needed(rate, 0.005):,}")
