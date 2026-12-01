import numpy as np

FENWICK = [470.0, 505.0, 540.0, 570.0, 595.0]   # FCFF, EUR million, years 1 to 5


def gradient(f, x, h):
    """Central-difference estimate of the gradient of f at x, one coordinate at a time."""
    ...


def hessian(f, x, h):
    """Finite-difference estimate of the Hessian of f at x, symmetric."""
    ...


def valuation(x, cash_flows):
    """Value with x = [rate, terminal_growth]."""
    ...


def valuation_gradient(x, cash_flows):
    """Exact [dV/drate, dV/dgrowth]."""
    ...


def valuation_hessian(x, cash_flows):
    """Exact 2 x 2 Hessian, ordered (rate, terminal growth)."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
x0 = np.array([0.075, 0.025])
print(valuation(x0, FENWICK))
