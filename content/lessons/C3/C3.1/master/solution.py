import numpy as np
from scipy.optimize import brentq


def implied_growth(price, last_dividend, rate):
    """Perpetual dividend growth at which the Gordon value equals `price`.

    From P = D0 (1 + g) / (r - g):  P r - P g = D0 + D0 g,  so  g = (P r - D0) / (P + D0).
    """
    if price <= 0 or last_dividend <= 0:
        raise ValueError("price and last_dividend must both be positive")
    return (price * rate - last_dividend) / (price + last_dividend)


def _two_stage_value(last_dividend, growth, years, terminal_growth, rate):
    """Dividends grow at `growth` for `years` years, then at `terminal_growth` for ever."""
    t = np.arange(1, years + 1)
    dividends = last_dividend * (1 + growth) ** t
    explicit = (dividends / (1 + rate) ** t).sum()
    final = last_dividend * (1 + growth) ** years
    terminal = final * (1 + terminal_growth) / (rate - terminal_growth) / (1 + rate) ** years
    return float(explicit + terminal)


def implied_near_term_growth(price, last_dividend, rate, terminal_growth, years):
    """Constant growth for `years` years, then `terminal_growth`, that reproduces `price`."""
    if terminal_growth >= rate:
        raise ValueError(f"terminal growth {terminal_growth} must be below the required return {rate}")

    def gap(growth):
        return _two_stage_value(last_dividend, growth, years, terminal_growth, rate) - price

    low, high = -0.99, 2.0
    if gap(low) * gap(high) > 0:
        raise ValueError("no growth rate between -99% and +200% a year reproduces this price")
    return brentq(gap, low, high)


print("Eastmere, implied perpetual growth:", round(implied_growth(65.26, 3.3283, 0.07), 4))
print("Highveld, implied growth for five years:", round(implied_near_term_growth(348.23, 17.7946, 0.1165, 0.05, 5), 4))
