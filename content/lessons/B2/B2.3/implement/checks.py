import math

import numpy as np

from qcheck import check, expect

GILT = ((108 / 184 + np.arange(40)) / 2, np.concatenate([np.full(39, 0.75), [100.75]]), 2)
GILT_YIELD = 0.036616
EURO = (np.array([0.4, 1.4, 2.4, 3.4, 4.4, 5.4, 6.4]), np.array([4.25] * 6 + [104.25]), 1)


def ref_price(y, times, flows, m):
    return sum(f * (1 + y / m) ** (-m * t) for t, f in zip(times, flows))


def ref_slope(y, times, flows, m):
    """Complex-step derivative of the price: exact to machine precision, independent of the chain rule."""
    return ref_price(complex(y, 1e-30), times, flows, m).imag / 1e-30


def analytic_slope(y, times, flows, m):
    return sum(-t * f * (1 + y / m) ** (-m * t - 1) for t, f in zip(times, flows))


def ref_curvature(y, times, flows, m):
    """Complex step applied to the analytic slope: an exact second derivative."""
    return analytic_slope(complex(y, 1e-30), times, flows, m).imag / 1e-30


@check(
    "price: the gilt and an annual euro bond",
    concept="calc.derivative",
    feedback="Each payment is discounted by (1 + y/m) to the power -m t, where m t counts coupon periods to the "
    "payment. The price is the sum, and a yield at or below -m is outside the domain.",
)
def prices(s):
    for (times, flows, m), y, label in [(GILT, GILT_YIELD, "gilt"), (EURO, 0.045, "euro bond")]:
        expect.close(s.call("price", y, times, flows, m), ref_price(y, times, flows, m), kind="closed_form",
                     what=f"price({y}, times, flows, {m}) for the {label}")
    expect.raises(ValueError, s.fn("price"), -2.0, *GILT, what="price(-2.0, times, flows, 2)")


@check(
    "price_slope: the chain rule, with the inside moving at 1/m of the yield",
    concept="calc.chain_rule",
    feedback="For each payment the outside is u to the -m t and the inside is u = 1 + y/m, whose derivative is "
    "1/m. Their product gives -t CF (1 + y/m) to the -m t - 1. Without the factor 1/m a semi-annual bond's "
    "slope comes out twice as steep as it is.",
)
def slope(s):
    for (times, flows, m), y, label in [(GILT, GILT_YIELD, "gilt"), (EURO, 0.045, "euro bond")]:
        expect.close(s.call("price_slope", y, times, flows, m), ref_slope(y, times, flows, m), kind="closed_form",
                     what=f"price_slope({y}, times, flows, {m}) for the {label}")


@check(
    "price_curvature: the chain rule applied twice",
    concept="calc.differentiation_rules",
    feedback="Differentiate each term of the slope, -t CF (1 + y/m) to the -m t - 1, with the chain rule again: "
    "the exponent comes down and the inside contributes another 1/m, giving t (t + 1/m) CF (1 + y/m) to the "
    "-m t - 2. Every term is positive.",
)
def curvature(s):
    for (times, flows, m), y, label in [(GILT, GILT_YIELD, "gilt"), (EURO, 0.045, "euro bond"), (GILT, 0.09, "gilt at 9%")]:
        expect.close(s.call("price_curvature", y, times, flows, m), ref_curvature(y, times, flows, m), kind="closed_form",
                     what=f"price_curvature({y}, times, flows, {m}) for the {label}")


@check(
    "second_difference: three points, divided by the step squared",
    concept="calc.second_derivative",
    feedback="The second difference is (f(x + h) - 2 f(x) + f(x - h)) / h squared: the middle point counts twice, "
    "with a minus sign, and the denominator is h squared, not 2h.",
)
def second(s):
    cubic = lambda x: x**3 - x
    expect.close(s.call("second_difference", cubic, 1.0, 0.1), (cubic(1.1) - 2 * cubic(1.0) + cubic(0.9)) / 0.01,
                 kind="closed_form", what="second_difference(lambda x: x**3 - x, 1.0, 0.1)")
    expect.close(s.call("second_difference", math.exp, 0.2, 0.01), (math.exp(0.21) - 2 * math.exp(0.2) + math.exp(0.19)) / 1e-4,
                 kind="closed_form", what="second_difference(math.exp, 0.2, 0.01)")


@check(
    "A second difference with a step of 1e-4 agrees with the exact curvature",
    category="numerical",
    concept="calc.numerical_diff",
    feedback="At h = 1e-4 the second difference's truncation error (about h squared / 12 times the fourth "
    "derivative) and its rounding error (about 4 epsilon P / h squared) are both below one part in a hundred "
    "thousand for this gilt. If your curvature and your second difference of your price disagree by more, one "
    "of them is wrong.",
)
def agree(s):
    price_fn = s.fn("price")
    numeric = (price_fn(GILT_YIELD + 1e-4, *GILT) - 2 * price_fn(GILT_YIELD, *GILT) + price_fn(GILT_YIELD - 1e-4, *GILT)) / 1e-8
    expect.close(s.call("price_curvature", GILT_YIELD, *GILT), numeric, rel=1e-5, what="price_curvature(GILT_YIELD, *gilt)")


@check(
    "taylor_change: first and second order",
    concept="calc.taylor",
    feedback="To first order the price changes by P'(y) times the shock. The second-order estimate adds half of "
    "P''(y) times the shock squared. The result is a change in price, per 100 of face, not a new price.",
)
def taylor(s):
    for shock in (0.01, -0.0075):
        d1 = ref_slope(GILT_YIELD, *GILT) * shock
        d2 = d1 + 0.5 * ref_curvature(GILT_YIELD, *GILT) * shock**2
        expect.close(s.call("taylor_change", GILT_YIELD, shock, *GILT, 1), d1, kind="closed_form",
                     what=f"taylor_change(GILT_YIELD, {shock}, *gilt, 1)")
        expect.close(s.call("taylor_change", GILT_YIELD, shock, *GILT, 2), d2, kind="closed_form",
                     what=f"taylor_change(GILT_YIELD, {shock}, *gilt, 2)")


@check(
    "Halving the shock: first-order error down about four times, second-order about eight",
    category="numerical",
    concept="calc.taylor",
    feedback="The first-order estimate leaves out a term in the shock squared and the second-order estimate one in "
    "the shock cubed, so halving the shock from 100 to 50 basis points should divide their errors against a full "
    "repricing by about 4 and about 8.",
)
def scaling(s):
    errors = {}
    for order in (1, 2):
        errors[order] = [abs(s.call("taylor_change", GILT_YIELD, shock, *GILT, order)
                             - (ref_price(GILT_YIELD + shock, *GILT) - ref_price(GILT_YIELD, *GILT))) for shock in (0.01, 0.005)]
    first, second = errors[1][0] / errors[1][1], errors[2][0] / errors[2][1]
    expect.true(3.5 < first < 4.5, f"Halving the shock divided the first-order error by {first:.2f}, not about 4.")
    expect.true(7.0 < second < 9.0, f"Halving the shock divided the second-order error by {second:.2f}, not about 8.")


@check(
    "No shock, no change; only orders 1 and 2",
    category="edge",
    concept="calc.taylor",
    feedback="A shock of zero changes nothing, at either order. The brief defines only first and second order: "
    "raise `ValueError` for anything else rather than guess what was meant.",
)
def edges(s):
    for order in (1, 2):
        expect.close(s.call("taylor_change", GILT_YIELD, 0.0, *GILT, order), 0.0, kind="closed_form",
                     what=f"taylor_change(GILT_YIELD, 0.0, *gilt, {order})")
    expect.raises(ValueError, s.fn("taylor_change"), GILT_YIELD, 0.01, *GILT, 3, what="taylor_change(GILT_YIELD, 0.01, *gilt, 3)")
