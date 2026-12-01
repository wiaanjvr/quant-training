import numpy as np

# The 1.5% gilt of 2046 (VHB021): 40 semi-annual payments, the first in 108 of the coupon period's 184 days.
M = 2
GILT_TIMES = (108 / 184 + np.arange(40)) / M
GILT_FLOWS = np.full(40, 100 * 0.015 / M)
GILT_FLOWS[-1] += 100
GILT_YIELD = 0.036616


def price(y, times, flows, m):
    """Price per 100 of face at yield y compounded m times a year."""
    if y <= -m:
        raise ValueError(f"a yield of {y} is outside the domain y > {-m}")
    return float((flows * (1 + y / m) ** (-m * times)).sum())


def price_slope(y, times, flows, m):
    """Exact P'(y): the chain rule gives -(m t) (1/m) (1 + y/m)^(-m t - 1) for each payment."""
    base = 1 + y / m
    return float((-times * flows * base ** (-m * times - 1)).sum())


def price_curvature(y, times, flows, m):
    """Exact P''(y): the chain rule again, on each term of P'(y)."""
    base = 1 + y / m
    return float((times * (times + 1 / m) * flows * base ** (-m * times - 2)).sum())


def second_difference(f, x, h):
    """Estimate of f''(x) from three points an absolute step h apart."""
    return (f(x + h) - 2 * f(x) + f(x - h)) / h**2


def taylor_change(y, shock, times, flows, m, order):
    """First- or second-order Taylor estimate of the price change when the yield moves by `shock`."""
    if order not in (1, 2):
        raise ValueError("order must be 1 or 2")
    change = price_slope(y, times, flows, m) * shock
    if order == 2:
        change += 0.5 * price_curvature(y, times, flows, m) * shock**2
    return change


# Try your functions here. Run executes this file; Submit assesses the functions.
gilt = (GILT_TIMES, GILT_FLOWS, M)
value = price(GILT_YIELD, *gilt)
print(f"Price {value:.4f}; modified duration {-price_slope(GILT_YIELD, *gilt) / value:.2f}; "
      f"convexity {price_curvature(GILT_YIELD, *gilt) / value:.1f}")
for shock in (0.01, 0.005):
    exact = price(GILT_YIELD + shock, *gilt) - value
    print(f"{shock:+.3f}: repriced {exact:+.4f}, first order {taylor_change(GILT_YIELD, shock, *gilt, 1):+.4f}, "
          f"second order {taylor_change(GILT_YIELD, shock, *gilt, 2):+.4f}")
