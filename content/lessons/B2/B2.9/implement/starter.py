import numpy as np


def two_asset_min_variance(sd1, sd2, rho):
    """(w1, w2, variance, multiplier) for the two-asset minimum-variance portfolio."""
    ...


def min_variance(cov, budget=1.0):
    """(weights, multiplier): least variance with weights adding up to budget."""
    ...


def min_variance_for_return(cov, mu, target):
    """(weights, budget_multiplier, return_multiplier) with a budget of one and an exact return target."""
    ...


def target_sensitivity(cov, mu, target, h):
    """Central-difference derivative of the least variance with respect to the return target."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
print(two_asset_min_variance(0.20, 0.10, 0.0))
