# Explore: how fast Fenwick Medical's value moves with the discount rate. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np

cash_flows = np.array([470.0, 505.0, 540.0, 570.0, 595.0])   # FCFF, EUR million, years 1 to 5
g = 0.025                                                     # terminal growth
years = np.arange(1, len(cash_flows) + 1)
N = len(cash_flows)


def value(r):
    """Tobias's valuation, EUR million, at discount rate r."""
    terminal = cash_flows[-1] * (1 + g) / (r - g)
    return (cash_flows * (1 + r) ** -years).sum() + terminal * (1 + r) ** -N


def slope(r):
    """The derivative of value, from the power and product rules."""
    terminal_part = cash_flows[-1] * (1 + g) * ((r - g) ** -2 * (1 + r) ** -N + N * (r - g) ** -1 * (1 + r) ** (-N - 1))
    return -(years * cash_flows * (1 + r) ** (-years - 1)).sum() - terminal_part


forward = lambda f, x, h: (f(x + h) - f(x)) / h
central = lambda f, x, h: (f(x + h) - f(x - h)) / (2 * h)
errors = lambda h: (abs(forward(value, rate, h) - slope(rate)), abs(central(value, rate, h) - slope(rate)))

rate = 0.075
h = 0.01
print(f"Value at {rate:.2%}: EUR {value(rate):,.2f}m; slope {slope(rate):,.1f} per unit of rate, "
      f"{slope(rate) * 1e-4:,.2f} per basis point")
fwd_err, cen_err = errors(h)
print(f"h = {h:g}: forward error {fwd_err:.3e}, central error {cen_err:.3e}")
