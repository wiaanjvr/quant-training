import numpy as np


def chord_gap(f, x, y, theta):
    """theta f(x) + (1 - theta) f(y) - f(theta x + (1 - theta) y)."""
    ...


def chord_search(f, low, high, trials, rng):
    """The smallest chord gap over `trials` random chords drawn from rng."""
    ...


def curvature_verdict(hessian, tol=1e-10):
    """'convex', 'concave', 'linear' or 'neither' from the eigenvalues of a symmetric Hessian."""
    ...


def jensen_gap(f, values, weights):
    """sum(w f(x)) - f(sum(w x)), for non-negative weights adding up to one."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
rng = np.random.default_rng(20261201)
print(chord_search(lambda x: x**3, -1.0, 1.0, 1000, rng))
