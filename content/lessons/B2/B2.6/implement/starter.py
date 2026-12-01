import numpy as np
from scipy.optimize import brentq


def stationary_points(df, a, b, n):
    """Sorted roots of df in [a, b] where it changes sign, located with brentq on n equal sub-intervals."""
    ...


def classify(curvature, tol=1e-9):
    """'minimum', 'maximum', 'saddle' or 'inconclusive' from a second derivative or a Hessian."""
    ...


def best_on_interval(f, df, a, b, n, goal):
    """(x, f(x)) for the smallest ('min') or largest ('max') value of f on [a, b]."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
f = lambda x: 3 * x**4 - 4 * x**3 - 12 * x**2 + 5
df = lambda x: 12 * x**3 - 12 * x**2 - 24 * x
print(stationary_points(df, -2.13, 3.07, 1000))
