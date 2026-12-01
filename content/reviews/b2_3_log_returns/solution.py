import numpy as np


def log_return_taylor(r, order):
    """Taylor polynomial of ln(1 + r) around 0, of order 1, 2 or 3.

    The derivatives of ln(1 + r) are 1/(1 + r), -1/(1 + r)^2 and 2/(1 + r)^3: 1, -1 and 2 at r = 0."""
    if order not in (1, 2, 3):
        raise ValueError("order must be 1, 2 or 3")
    r = np.asarray(r, dtype=float)
    terms = [r, -r**2 / 2, r**3 / 3]
    return sum(terms[:order])


def taylor_error(r, order):
    """Absolute error of the order-n polynomial against the exact log return."""
    return np.abs(log_return_taylor(r, order) - np.log1p(r))


for order in (1, 2, 3):
    print(order, float(taylor_error(-0.20, order)))
