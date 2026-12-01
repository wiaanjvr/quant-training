import numpy as np

K = np.array([4e-7, 1e-7, 2.5e-7])     # cost of a sale of x euros is k x^2 euros
AMOUNT = 1_000_000.0


def cheapest_sales(k, amount):
    """Lagrange: 2 k_i x_i = lambda for every holding, and the sales add up to the amount."""
    k = np.asarray(k, dtype=float)
    multiplier = 2 * amount / (1 / k).sum()
    return multiplier / (2 * k), float(multiplier)


def total_cost(sales, k):
    """Sum of k x^2 over the holdings."""
    return float((np.asarray(k, dtype=float) * np.asarray(sales, dtype=float) ** 2).sum())


def marginal_cost(k, amount, h):
    """Re-solve either side of the amount: the slope of the least cost, which the multiplier predicts."""
    least = lambda a: total_cost(cheapest_sales(k, a)[0], k)
    return (least(amount + h) - least(amount - h)) / (2 * h)


sales, multiplier = cheapest_sales(K, AMOUNT)
print(sales.round(0), round(total_cost(sales, K), 2), multiplier, marginal_cost(K, AMOUNT, 100.0))
