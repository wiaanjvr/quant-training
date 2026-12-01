import numpy as np


def capital_needed(first_payment, growth, rate, years=None):
    """Capital needed today to fund a payment that grows each year, for ever or for `years` years."""
    if years is None:
        if growth >= rate:
            raise ValueError("a payment growing at or above the rate for ever has no finite value")
        return first_payment / (rate - growth)
    payments = first_payment * (1 + growth) ** np.arange(years)
    return float((payments / (1 + rate) ** np.arange(1, years + 1)).sum())
