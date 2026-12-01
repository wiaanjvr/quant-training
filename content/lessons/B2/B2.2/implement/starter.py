import numpy as np

FENWICK = [470.0, 505.0, 540.0, 570.0, 595.0]   # FCFF, EUR million, years 1 to 5


def forward_difference(f, x, h):
    """Forward-difference estimate of f'(x) with an absolute step h."""
    ...


def central_difference(f, x, h):
    """Central-difference estimate of f'(x) with an absolute step h."""
    ...


def dcf_value(rate, cash_flows, terminal_growth):
    """Value of years 1 to N of cash flows plus a growing terminal value, discounted annually at `rate`."""
    ...


def dcf_slope(rate, cash_flows, terminal_growth):
    """The exact derivative of dcf_value with respect to the rate, from the differentiation rules."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
print(dcf_value(0.075, FENWICK, 0.025))
print(dcf_slope(0.075, FENWICK, 0.025))
