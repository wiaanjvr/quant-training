import numpy as np


def covered_call_profit(spot_now, strike, premium, prices):
    """Profit per share at expiry of a share held with one call sold against it."""
    prices = np.asarray(prices, dtype=float)
    return prices - spot_now + premium - np.maximum(prices - strike, 0.0)


def regret_price(strike, premium):
    """The price at expiry above which selling the call left the family worse off."""
    return strike + premium


print(covered_call_profit(132.57, 145.0, 9.10, np.array([100.0, 132.57, 145.0, 170.0])).round(2))
print(regret_price(145.0, 9.10))
