import numpy as np

FENWICK = [470.0, 505.0, 540.0, 570.0, 595.0]   # FCFF, EUR million, years 1 to 5


def forward_difference(f, x, h):
    """Forward-difference estimate of f'(x) with an absolute step h. Error about (h / 2) f''(x)."""
    return (f(x + h) - f(x)) / h


def central_difference(f, x, h):
    """Central-difference estimate of f'(x) with an absolute step h. Error about (h**2 / 6) f'''(x)."""
    return (f(x + h) - f(x - h)) / (2 * h)


def dcf_value(rate, cash_flows, terminal_growth):
    """Value of years 1 to N of cash flows plus a growing terminal value, discounted annually at `rate`."""
    if rate <= terminal_growth or rate <= -1:
        raise ValueError(f"a discount rate of {rate} must exceed the terminal growth rate {terminal_growth}")
    flows = np.asarray(cash_flows, dtype=float)
    years = np.arange(1, len(flows) + 1)
    terminal = flows[-1] * (1 + terminal_growth) / (rate - terminal_growth)
    return float((flows * (1 + rate) ** -years).sum() + terminal * (1 + rate) ** -len(flows))


def dcf_slope(rate, cash_flows, terminal_growth):
    """The exact derivative of dcf_value with respect to the rate, from the differentiation rules."""
    if rate <= terminal_growth or rate <= -1:
        raise ValueError(f"a discount rate of {rate} must exceed the terminal growth rate {terminal_growth}")
    flows = np.asarray(cash_flows, dtype=float)
    years = np.arange(1, len(flows) + 1)
    last = len(flows)
    years_part = -(years * flows * (1 + rate) ** (-years - 1)).sum()       # power rule, term by term
    gap = rate - terminal_growth
    terminal_part = -flows[-1] * (1 + terminal_growth) * (                   # product rule
        gap**-2 * (1 + rate) ** -last + last * gap**-1 * (1 + rate) ** (-last - 1)
    )
    return float(years_part + terminal_part)


# Try your functions here. Run executes this file; Submit assesses the functions.
value = dcf_value(0.075, FENWICK, 0.025)
slope = dcf_slope(0.075, FENWICK, 0.025)
check = central_difference(lambda r: dcf_value(r, FENWICK, 0.025), 0.075, 1e-6)
print(f"Value EUR {value:,.2f}m; slope {slope:,.1f} per unit of rate; {slope * 1e-4:,.2f} per basis point")
print(f"Central difference with h = 1e-6: {check:,.4f} (relative gap {abs(check / slope - 1):.1e})")
