import numpy as np
from scipy.optimize import brentq


def yield_to_maturity(price, coupon_rate, years):
    """Annual rate that discounts the coupons and the 100 repaid at maturity back to `price`."""
    periods = np.arange(1, years + 1)
    payments = np.full(years, coupon_rate * 100.0)
    payments[-1] += 100.0
    f = lambda y: float(np.sum(payments / (1 + y) ** periods)) - price  # noqa: E731
    if f(-0.99) * f(1.0) > 0:
        raise ValueError(f"no yield between -99% and 100% gives a price of {price}")
    return brentq(f, -0.99, 1.0)
