import numpy as np

# The 1.5% gilt of 2046 (VHB021): 40 semi-annual payments, the first in 108 of the coupon period's 184 days.
M = 2
GILT_TIMES = (108 / 184 + np.arange(40)) / M
GILT_FLOWS = np.full(40, 100 * 0.015 / M)
GILT_FLOWS[-1] += 100
GILT_YIELD = 0.036616


def price(y, times, flows, m):
    """Price per 100 of face at yield y compounded m times a year."""
    ...


def price_slope(y, times, flows, m):
    """Exact P'(y), from the chain rule."""
    ...


def price_curvature(y, times, flows, m):
    """Exact P''(y), from the chain rule applied twice."""
    ...


def second_difference(f, x, h):
    """Estimate of f''(x) from three points an absolute step h apart."""
    ...


def taylor_change(y, shock, times, flows, m, order):
    """First- or second-order Taylor estimate of the price change when the yield moves by `shock`."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
print(price(GILT_YIELD, GILT_TIMES, GILT_FLOWS, M))
