import math

import numpy as np

from qcheck import check, expect

FENWICK = [470.0, 505.0, 540.0, 570.0, 595.0]


def reference_value(rate, flows, g):
    """The valuation written out term by term; it accepts complex rates for the complex-step derivative."""
    n = len(flows)
    total = sum(f * (1 + rate) ** -(k + 1) for k, f in enumerate(flows))
    return total + flows[-1] * (1 + g) / (rate - g) * (1 + rate) ** -n


def exact_slope(rate, flows, g):
    """Complex-step derivative: Im V(r + i t) / t with t = 1e-30. No subtraction, so no cancellation: it is
    exact to machine precision, an independent reference for the analytic slope."""
    return reference_value(complex(rate, 1e-30), flows, g).imag / 1e-30


def cubic(x):
    return x**3 - 2 * x


@check(
    "forward_difference: the change over one step, divided by the step",
    concept="calc.numerical_diff",
    feedback="The forward difference is (f(x + h) - f(x)) / h: evaluate the function you are given at x + h and "
    "at x. It must work for any function, including a lambda.",
)
def forward(s):
    expect.close(s.call("forward_difference", cubic, 1.5, 0.1), (cubic(1.6) - cubic(1.5)) / 0.1, kind="closed_form",
                 what="forward_difference(cubic, 1.5, 0.1)")
    expect.close(s.call("forward_difference", math.exp, 0.0, 0.01), (math.exp(0.01) - 1) / 0.01, kind="closed_form",
                 what="forward_difference(math.exp, 0.0, 0.01)")


@check(
    "central_difference: one step either side, divided by twice the step",
    concept="calc.numerical_diff",
    feedback="The central difference is (f(x + h) - f(x - h)) / (2h). The two points are 2h apart, so the "
    "denominator is 2h, not h.",
)
def central(s):
    expect.close(s.call("central_difference", cubic, 1.5, 0.1), (cubic(1.6) - cubic(1.4)) / 0.2, kind="closed_form",
                 what="central_difference(cubic, 1.5, 0.1)")
    expect.close(s.call("central_difference", lambda x: 100 / (1 + x), 0.05, 0.001),
                 (100 / 1.051 - 100 / 1.049) / 0.002, kind="closed_form",
                 what="central_difference(lambda x: 100 / (1 + x), 0.05, 0.001)")


@check(
    "Halving the step halves the forward error and quarters the central one",
    category="numerical",
    concept="calc.numerical_diff",
    feedback="For e to the x at 0.5, the forward difference's error is about (h / 2) f''(x) and the central "
    "difference's about (h squared / 6) f'''(x), so halving h from 0.01 to 0.005 should divide them by about 2 "
    "and 4. If your ratios differ, one of the formulas is not the one asked for.",
)
def orders(s):
    truth = math.exp(0.5)
    fwd = [abs(s.call("forward_difference", math.exp, 0.5, h) - truth) for h in (0.01, 0.005)]
    cen = [abs(s.call("central_difference", math.exp, 0.5, h) - truth) for h in (0.01, 0.005)]
    expect.true(1.9 < fwd[0] / fwd[1] < 2.1, f"Halving h divided the forward error by {fwd[0] / fwd[1]:.2f}, not about 2.")
    expect.true(3.9 < cen[0] / cen[1] < 4.1, f"Halving h divided the central error by {cen[0] / cen[1]:.2f}, not about 4.")


@check(
    "dcf_value: Fenwick Medical and a one-year forecast",
    concept="fin.compounding",
    feedback="Discount the cash flow of year k by (1 + r) to the -k, and add the terminal value, FCFF_N(1 + g) / "
    "(r - g), discounted by the same N years as the last forecast cash flow.",
)
def value(s):
    expect.close(s.call("dcf_value", 0.075, FENWICK, 0.025), reference_value(0.075, FENWICK, 0.025), kind="closed_form",
                 what="dcf_value(0.075, FENWICK, 0.025)")
    expect.close(s.call("dcf_value", 0.09, np.array([120.0]), 0.03), reference_value(0.09, [120.0], 0.03), kind="closed_form",
                 what="dcf_value(0.09, np.array([120.0]), 0.03)")


@check(
    "A discount rate at or below the terminal growth rate has no finite value",
    category="edge",
    concept="calc.limits",
    feedback="As r falls towards g, (r - g) to the -1 grows without bound: the terminal value tends to infinity. "
    "At r = g the formula divides by zero, and below it returns a negative value for a growing stream. Raise "
    "`ValueError` in both cases rather than return a number.",
)
def domain(s):
    fn = s.fn("dcf_value")
    expect.raises(ValueError, fn, 0.025, FENWICK, 0.025, what="dcf_value(0.025, FENWICK, 0.025)")
    expect.raises(ValueError, fn, 0.02, FENWICK, 0.025, what="dcf_value(0.02, FENWICK, 0.025)")


@check(
    "dcf_slope for Fenwick Medical, to one part in a billion",
    concept="calc.differentiation_rules",
    feedback="Differentiate term by term (sum rule). Each forecast year gives -k FCFF_k (1 + r) to the -k - 1 "
    "(power rule). The terminal term is a product of (r - g) to the -1 and (1 + r) to the -N, so it needs the "
    "product rule: both factors change with r.",
)
def slope(s):
    expect.close(s.call("dcf_slope", 0.075, FENWICK, 0.025), exact_slope(0.075, FENWICK, 0.025), kind="closed_form",
                 what="dcf_slope(0.075, FENWICK, 0.025)")


@check(
    "dcf_slope for other forecasts: one year, ten years, an early loss",
    concept="calc.differentiation_rules",
    feedback="The slope must follow the length of the forecast: the year index k and the terminal exponent N "
    "come from `cash_flows`, not from Fenwick's five years. A negative cash flow is differentiated like any other.",
)
def other_slopes(s):
    cases = [(0.09, [120.0], 0.03), (0.11, [-40.0, 15.0, 60.0, 95.0, 120.0, 140.0, 150.0, 158.0, 164.0, 170.0], 0.04),
             (0.06, [1_000.0, 1_000.0, 1_000.0], 0.0)]
    for rate, flows, g in cases:
        expect.close(s.call("dcf_slope", rate, flows, g), exact_slope(rate, flows, g), kind="closed_form",
                     what=f"dcf_slope({rate}, {len(flows)} years of cash flows, {g})")


@check(
    "The exact slope and a central difference agree",
    category="numerical",
    concept="calc.derivative",
    feedback="A central difference of your dcf_value with h = 1e-6 is accurate to about one part in a billion "
    "here (its error is about h squared / 6 times the third derivative), so it should agree with dcf_slope to "
    "within one part in a million. If it does not, either the value or the slope is wrong; the sign of a "
    "valuation's slope with respect to its discount rate is negative.",
)
def agree(s):
    value_fn = s.fn("dcf_value")
    for rate, flows, g in [(0.075, FENWICK, 0.025), (0.12, [80.0, 95.0, 110.0], 0.05)]:
        numeric = (value_fn(rate + 1e-6, flows, g) - value_fn(rate - 1e-6, flows, g)) / 2e-6
        expect.close(s.call("dcf_slope", rate, flows, g), numeric, kind="numerical", what=f"dcf_slope({rate}, ...)")


@check(
    "Just above the terminal growth rate, only the exact slope will do",
    category="edge",
    concept="calc.derivative",
    feedback="With the discount rate a hundredth of a percentage point above terminal growth, the value curves "
    "so sharply that a finite difference with any ordinary step is out by far more than one part in a billion. "
    "dcf_slope must be the derivative worked out with the rules, not an estimate.",
)
def near_growth(s):
    expect.close(s.call("dcf_slope", 0.0251, FENWICK, 0.025), exact_slope(0.0251, FENWICK, 0.025), kind="closed_form",
                 what="dcf_slope(0.0251, FENWICK, 0.025)")
