import numpy as np


def left_sum(f, a, b, n):
    """Left Riemann sum of f over [a, b] with n slices: error proportional to h."""
    width = (b - a) / n
    return float(width * f(np.linspace(a, b, n + 1)[:-1]).sum())


def midpoint_sum(f, a, b, n):
    """Midpoint rule over [a, b] with n slices: error proportional to h squared."""
    width = (b - a) / n
    return float(width * f(np.linspace(a, b, n + 1)[:-1] + width / 2).sum())


def trapezoid_rule(f, a, b, n):
    """Trapezoid rule over [a, b] with n slices: error proportional to h squared."""
    width = (b - a) / n
    y = f(np.linspace(a, b, n + 1))
    return float(width * (y.sum() - (y[0] + y[-1]) / 2))


def simpson_rule(f, a, b, n):
    """Simpson's rule over [a, b] with an even number n of slices: error proportional to h to the fourth."""
    if n % 2:
        raise ValueError("Simpson's rule needs an even number of slices")
    width = (b - a) / n
    y = f(np.linspace(a, b, n + 1))
    return float(width / 3 * (y[0] + y[-1] + 4 * y[1:-1:2].sum() + 2 * y[2:-1:2].sum()))


def pv_constant_income(income, rate, years):
    """Present value of `income` a year, paid continuously, at a continuously compounded `rate`.

    The integral of income e^(-rt) from 0 to T is income (1 - e^(-rT)) / r; its limit at r = 0 is income T."""
    if rate == 0:
        return float(income * years)
    return float(income * -np.expm1(-rate * years) / rate)


# Try your functions here. Run executes this file; Submit assesses the functions.
discounted = lambda t: 120_000 * np.exp(-0.04 * t)
exact = pv_constant_income(120_000, 0.04, 10)
for rule in (left_sum, midpoint_sum, trapezoid_rule, simpson_rule):
    print(f"{rule.__name__:>15}: error {abs(rule(discounted, 0, 10, 10) - exact):.2e} with 10 slices, "
          f"{abs(rule(discounted, 0, 10, 20) - exact):.2e} with 20")
