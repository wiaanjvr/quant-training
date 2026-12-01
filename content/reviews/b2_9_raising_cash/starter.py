import numpy as np

K = np.array([4e-7, 1e-7, 2.5e-7])     # cost of a sale of x euros is k x^2 euros
AMOUNT = 1_000_000.0


def cheapest_sales(k, amount):
    """(sales, multiplier): the least-cost sales raising exactly `amount`."""
    ...


def total_cost(sales, k):
    """Sum of k x^2 over the holdings."""
    ...


def marginal_cost(k, amount, h):
    """Central-difference derivative of the least total cost with respect to the amount."""
    ...
