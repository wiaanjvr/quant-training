"""Tobias's valuation of Fenwick Medical (FNM), EUR million, and its exact derivative (lesson B2.2).

    value(rate)  the discounted value of the five-year FCFF forecast plus a terminal value growing at 2.5%
    slope(rate)  the exact derivative of value with respect to the discount rate, from the rules
"""
import numpy as np

CASH_FLOWS = np.array([470.0, 505.0, 540.0, 570.0, 595.0])   # FCFF, EUR million, years 1 to 5
TERMINAL_GROWTH = 0.025
RATE = 0.075                                                  # Tobias's discount rate

_YEARS = np.arange(1, len(CASH_FLOWS) + 1)
_N = len(CASH_FLOWS)


def value(rate):
    """Value in EUR million at the discount rate `rate` (annual, year-end cash flows)."""
    terminal = CASH_FLOWS[-1] * (1 + TERMINAL_GROWTH) / (rate - TERMINAL_GROWTH)
    return float((CASH_FLOWS * (1 + rate) ** -_YEARS).sum() + terminal * (1 + rate) ** -_N)


def slope(rate):
    """The exact derivative of `value`, EUR million per unit of rate."""
    gap = rate - TERMINAL_GROWTH
    years_part = -(_YEARS * CASH_FLOWS * (1 + rate) ** (-_YEARS - 1)).sum()
    terminal_part = -CASH_FLOWS[-1] * (1 + TERMINAL_GROWTH) * (gap**-2 * (1 + rate) ** -_N + _N * gap**-1 * (1 + rate) ** (-_N - 1))
    return float(years_part + terminal_part)
