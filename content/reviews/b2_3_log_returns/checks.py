import math

import numpy as np

from qcheck import check, expect, short


@check("The three Taylor polynomials", concept="calc.taylor",
       feedback="Around 0, ln(1 + r) has value 0 and derivatives 1, -1 and 2, so the polynomials are r, then "
       "r - r^2/2, then r - r^2/2 + r^3/3 (the third derivative, 2, divided by 3 factorial, 6).")
def polynomials(s):
    for r in (0.05, -0.2):
        for order, want in [(1, r), (2, r - r**2 / 2), (3, r - r**2 / 2 + r**3 / 3)]:
            expect.close(s.call("log_return_taylor", r, order), want, kind="closed_form", what=f"log_return_taylor({r}, {order})")


@check("Errors in a -20% month and a +20% one", concept="calc.second_derivative",
       feedback="The error is the distance between the polynomial and ln(1 + r), computed exactly with `np.log1p`. "
       "It is never negative.")
def bad_month(s):
    for order in (1, 2, 3):
        poly = [-0.2, -0.2 - 0.02, -0.2 - 0.02 - 0.008 / 3][order - 1]
        expect.close(s.call("taylor_error", -0.2, order), abs(poly - math.log1p(-0.2)), kind="closed_form",
                     what=f"taylor_error(-0.2, {order})")
    good = 0.2 - 0.02
    expect.close(s.call("taylor_error", 0.2, 2), abs(good - math.log1p(0.2)), kind="closed_form",
                 what="taylor_error(0.2, 2)")


@check("Arrays of returns, and only orders 1 to 3", category="edge", concept="calc.taylor",
       feedback="Use NumPy arithmetic so that an array of returns gives an array of results, and raise `ValueError` "
       "for an order the brief does not define.")
def arrays(s):
    r = np.array([-0.1, 0.0, 0.02])
    got = s.call("log_return_taylor", r, 2)
    expect.true(isinstance(got, np.ndarray) and got.shape == (3,), f"`log_return_taylor(np.array([-0.1, 0.0, 0.02]), 2)` gave {short(got)}.")
    expect.raises(ValueError, s.fn("log_return_taylor"), 0.01, 4, what="log_return_taylor(0.01, 4)")


@check("Each order's error shrinks one power faster", category="numerical", concept="calc.taylor",
       feedback="The order-n polynomial leaves out the term in r to the n + 1, so for a small return, halving r "
       "should divide its error by about 4, 8 and 16 for orders 1, 2 and 3.")
def scaling(s):
    for order, factor in [(1, 4), (2, 8), (3, 16)]:
        ratio = float(s.call("taylor_error", 0.01, order) / s.call("taylor_error", 0.005, order))
        expect.true(0.9 * factor < ratio < 1.1 * factor, f"For order {order}, halving r divided the error by {ratio:.2f}, not about {factor}.")
