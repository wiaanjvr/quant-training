import math

import numpy as np

from advisers_model import simulate_success


def success_rate(successes):
    """Share of successful paths."""
    ...


def standard_error(rate, n):
    """Standard error of a success rate estimated from n paths."""
    ...


def runs_apart(rate_1, n_1, rate_2, n_2):
    """Standard errors of the difference between two independent runs."""
    ...


def paths_needed(rate, target_se):
    """Smallest number of paths with a standard error of at most target_se."""
    ...


def running_rate(successes):
    """Success rate after 1, 2, ..., n paths."""
    ...


def estimate(n, rng):
    """(rate, standard error) from one run of the model with n paths."""
    ...
