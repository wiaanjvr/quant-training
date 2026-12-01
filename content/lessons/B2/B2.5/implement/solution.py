import numpy as np

FENWICK = [470.0, 505.0, 540.0, 570.0, 595.0]   # FCFF, EUR million, years 1 to 5


def gradient(f, x, h):
    """Central-difference estimate of the gradient of f at x, one coordinate at a time."""
    x = np.asarray(x, dtype=float)
    result = np.zeros(len(x))
    for i in range(len(x)):
        step = np.zeros(len(x))
        step[i] = h
        result[i] = (f(x + step) - f(x - step)) / (2 * h)
    return result


def hessian(f, x, h):
    """Finite-difference estimate of the Hessian of f at x: second differences and the four-point formula."""
    x = np.asarray(x, dtype=float)
    size = len(x)
    unit = np.eye(size) * h
    centre = f(x)
    result = np.zeros((size, size))
    for i in range(size):
        result[i, i] = (f(x + unit[i]) - 2 * centre + f(x - unit[i])) / h**2
        for j in range(i + 1, size):
            cross = (f(x + unit[i] + unit[j]) - f(x + unit[i] - unit[j])
                     - f(x - unit[i] + unit[j]) + f(x - unit[i] - unit[j])) / (4 * h**2)
            result[i, j] = result[j, i] = cross
    return result


def _parts(x, cash_flows):
    rate, growth = float(x[0]), float(x[1])
    if rate <= growth:
        raise ValueError("the discount rate must exceed the terminal growth rate")
    flows = np.asarray(cash_flows, dtype=float)
    return rate, growth, flows, np.arange(1, len(flows) + 1), len(flows), flows[-1]


def valuation(x, cash_flows):
    """Value with x = [rate, terminal_growth]."""
    rate, growth, flows, years, last, final = _parts(x, cash_flows)
    return float((flows * (1 + rate) ** -years).sum() + final * (1 + growth) / (rate - growth) * (1 + rate) ** -last)


def valuation_gradient(x, cash_flows):
    """Exact [dV/drate, dV/dgrowth]: B2.2's slope, and the quotient rule on the terminal term."""
    rate, growth, flows, years, last, final = _parts(x, cash_flows)
    gap = rate - growth
    d_rate = (-(years * flows * (1 + rate) ** (-years - 1)).sum()
              - final * (1 + growth) * (gap**-2 * (1 + rate) ** -last + last * gap**-1 * (1 + rate) ** (-last - 1)))
    d_growth = final * (1 + rate) ** (1 - last) / gap**2
    return np.array([d_rate, d_growth])


def valuation_hessian(x, cash_flows):
    """Exact Hessian ordered (rate, terminal growth): each partial differentiated once more."""
    rate, growth, flows, years, last, final = _parts(x, cash_flows)
    gap = rate - growth
    d_rate_rate = ((years * (years + 1) * flows * (1 + rate) ** (-years - 2)).sum()
                   + final * (1 + growth) * (2 * gap**-3 * (1 + rate) ** -last + 2 * last * gap**-2 * (1 + rate) ** (-last - 1)
                                             + last * (last + 1) * gap**-1 * (1 + rate) ** (-last - 2)))
    d_rate_growth = final * ((1 - last) * (1 + rate) ** -last * gap**-2 - 2 * (1 + rate) ** (1 - last) * gap**-3)
    d_growth_growth = 2 * final * (1 + rate) ** (1 - last) / gap**3
    return np.array([[d_rate_rate, d_rate_growth], [d_rate_growth, d_growth_growth]])


# Try your functions here. Run executes this file; Submit assesses the functions.
x0 = np.array([0.075, 0.025])
value = lambda x: valuation(x, FENWICK)
print("value", round(valuation(x0, FENWICK), 2))
print("exact gradient", valuation_gradient(x0, FENWICK), "numerical", gradient(value, x0, 1e-6))
print("exact Hessian", valuation_hessian(x0, FENWICK), "numerical", hessian(value, x0, 1e-4), sep="\n")
