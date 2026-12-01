import ast
from decimal import Decimal, getcontext

import numpy as np
from scipy.optimize import brentq

from qcheck import check, expect, short

getcontext().prec = 60


def exact_plan(payment, rate, years, m):
    """A((1 + i)^n - 1)/i to 60 significant digits, and nA at i = 0: an independent reference."""
    i = Decimal(float(rate)) / Decimal(m)
    n = m * years
    if i == 0:
        return float(Decimal(payment) * n)
    return float(Decimal(payment) * (((1 + i).ln() * n).exp() - 1) / i)


def exact_rate(payment, target, years, m):
    return brentq(lambda r: exact_plan(payment, r, years, m) - target, -0.5, 0.5, xtol=1e-15)


def plan(s, rate, payment=500, years=10, m=12):
    return s.call("plan_value", payment, rate, years, m), f"plan_value({payment}, {rate}, {years}, {m})"


@check(
    "GBP 500 a month for ten years at 4%",
    concept="calc.functions",
    feedback="Each payment grows for the periods left after it is made. Added up, that is a geometric series: "
    "the payment times ((1 + rate/m) to the n, minus 1) divided by rate/m, the rate per period, with n = m times "
    "years payments.",
)
def ordinary(s):
    got, what = plan(s, 0.04)
    expect.close(got, exact_plan(500, 0.04, 10, 12), kind="closed_form", what=what)


@check(
    "At exactly 0% the plan is worth what was paid in",
    concept="calc.limits",
    feedback="The formula is 0/0 at a 0% rate, but its limit is n times the payment: the fraction is a sum of n "
    "powers of (1 + rate/m), each tending to 1. A continuous plan_value returns that limit at 0 instead of raising "
    "or returning nan.",
)
def at_zero(s):
    for rate in (0.0, 0):
        got, what = plan(s, rate)
        expect.close(got, 60_000.0, kind="closed_form", what=what)
    got, what = plan(s, 0.0, payment=1_250, years=3, m=4)
    expect.close(got, 15_000.0, kind="closed_form", what=what)


@check(
    "Rates within a whisker of zero, to one part in a billion",
    concept="calc.exp_log",
    feedback="Near 0%, (1 + rate/m) to the n is very close to 1, and subtracting 1 from it wipes out most of the "
    "digits that matter; dividing by a tiny rate/m then magnifies what is left. Compute (1 + rate/m) to the n "
    "minus 1 as `np.expm1(n * np.log1p(rate / m))`, which never forms the nearly equal numbers.",
)
def near_zero(s):
    for rate in (1e-9, -1e-9, 1e-12, 1e-15, -1e-15, 3e-7):
        got, what = plan(s, rate)
        expect.close(got, exact_plan(500, rate, 10, 12), kind="closed_form", what=what)


@check(
    "Negative rates, down to the edge of the domain",
    category="edge",
    concept="calc.functions",
    feedback="Negative rates shrink the balance, so the plan ends below what was paid in. As the rate approaches "
    "-m, each period wipes out almost everything and only the final payment survives: the value tends to one "
    "payment. Every rate above -m is inside the domain.",
)
def negative(s):
    for rate in (-0.005, -0.5):
        got, what = plan(s, rate)
        expect.close(got, exact_plan(500, rate, 10, 12), kind="closed_form", what=what)
    got, what = plan(s, -0.9, years=5, m=1)
    expect.close(got, exact_plan(500, -0.9, 5, 1), kind="closed_form", what=what)
    got, what = plan(s, -11.99, m=12)
    expect.close(got, exact_plan(500, -11.99, 10, 12), kind="closed_form", what=what)


@check(
    "Rates at or below -m raise ValueError",
    category="edge",
    concept="calc.functions",
    feedback="At a rate of -m the growth factor 1 + rate / m is zero, and below it negative: no balance can mean "
    "that. Check the domain before computing, for every rate in an array.",
)
def domain(s):
    fn = s.fn("plan_value")
    expect.raises(ValueError, fn, 500, -12.0, 10, 12, what="plan_value(500, -12.0, 10, 12)")
    expect.raises(ValueError, fn, 500, -1.5, 10, 1, what="plan_value(500, -1.5, 10, 1)")
    expect.raises(ValueError, fn, 500, np.array([0.02, -13.0]), 10, 12, what="plan_value(500, np.array([0.02, -13.0]), 10, 12)")


@check(
    "An array of rates, zero among them, gives an array of values",
    concept="ds.numpy_vectorisation",
    feedback="Camille's chart evaluates the plan at a whole grid of rates in one call. Work on the array element "
    "by element (`np.where` picks the limit where the rate is zero and the formula elsewhere) and return an "
    "array of the same shape.",
)
def vectorised(s):
    rates = np.array([-0.01, 0.0, 1e-10, 0.02, 0.04])
    got = s.call("plan_value", 500, rates, 10, 12)
    expect.true(isinstance(got, np.ndarray) and got.shape == rates.shape,
                f"`plan_value(500, np.array([-0.01, 0.0, 1e-10, 0.02, 0.04]), 10, 12)` should return an array of five "
                f"values, but it returned {short(got)}.")
    for rate, v in zip(rates, got):
        expect.close(float(v), exact_plan(500, rate, 10, 12), kind="closed_form", what=f"plan_value(500, rates, 10, 12)[rate = {rate}]")


@check(
    "The rate that turns GBP 500 a month into GBP 80,000",
    concept="calc.limits",
    feedback="The plan value is continuous and strictly increasing in the rate, so between a rate that falls "
    "short and one that overshoots there is exactly one rate that hits the target. `brentq` finds it from a "
    "function of the rate alone: a lambda that subtracts the target from plan_value.",
)
def target(s):
    for payment, goal, years, m in [(500, 80_000, 10, 12), (2_000, 30_000, 3, 4)]:
        expect.close(s.call("rate_for_target", payment, goal, years, m), exact_rate(payment, goal, years, m), kind="rate",
                     what=f"rate_for_target({payment}, {goal:_}, {years}, {m})")


@check(
    "A target equal to the total paid in needs 0%, and a smaller one a negative rate",
    category="edge",
    concept="calc.limits",
    feedback="When the target is exactly what goes in, the answer is 0%: the search lands on the point where the "
    "formula is 0/0, so plan_value must be continuous there. Below the total paid in, only a negative rate "
    "reaches the target.",
)
def target_edges(s):
    expect.close(s.call("rate_for_target", 500, 60_000, 10, 12), 0.0, kind="rate", what="rate_for_target(500, 60_000, 10, 12)")
    expect.close(s.call("rate_for_target", 500, 55_000, 10, 12), exact_rate(500, 55_000, 10, 12), kind="rate",
                 what="rate_for_target(500, 55_000, 10, 12)")


@check(
    "Targets no rate between -50% and +50% can reach raise ValueError",
    category="edge",
    concept="calc.functions",
    feedback="Before searching, evaluate the gap at both ends of the range. If it does not change sign, no rate in "
    "the range hits the target, and an error is more honest than whatever `brentq` would say.",
)
def unreachable(s):
    fn = s.fn("rate_for_target")
    expect.raises(ValueError, fn, 500, 5_000, 10, 12, what="rate_for_target(500, 5_000, 10, 12)")
    expect.raises(ValueError, fn, 500, 5_000_000, 10, 12, what="rate_for_target(500, 5_000_000, 10, 12)")


@check(
    "rate_for_target hands brentq a lambda",
    category="quality",
    concept="py.lambda",
    feedback="`brentq` needs a function of one variable, the rate. A `lambda r: plan_value(payment, r, years, m) "
    "- target` fixes everything else, as A1.5 and A3.11 showed, without a separate named function.",
)
def uses_lambda(s):
    node = s.function_node("rate_for_target")
    expect.true(node is not None, "I could not find a function called `rate_for_target`.")
    expect.true(any(isinstance(n, ast.Lambda) for n in ast.walk(node)), "`rate_for_target` does not use a `lambda`.")
