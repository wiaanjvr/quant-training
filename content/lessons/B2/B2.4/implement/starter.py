import numpy as np


def left_sum(f, a, b, n):
    """Left Riemann sum of f over [a, b] with n slices."""
    ...


def midpoint_sum(f, a, b, n):
    """Midpoint rule over [a, b] with n slices."""
    ...


def trapezoid_rule(f, a, b, n):
    """Trapezoid rule over [a, b] with n slices."""
    ...


def simpson_rule(f, a, b, n):
    """Simpson's rule over [a, b] with an even number n of slices."""
    ...


def pv_constant_income(income, rate, years):
    """Present value of `income` a year, paid continuously, at a continuously compounded `rate`."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
discounted = lambda t: 120_000 * np.exp(-0.04 * t)
print(simpson_rule(discounted, 0, 10, 10), pv_constant_income(120_000, 0.04, 10))
