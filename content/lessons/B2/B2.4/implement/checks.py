import ast
from decimal import Decimal, getcontext

import numpy as np
from scipy.integrate import quad

from qcheck import check, expect

getcontext().prec = 50
RULES = ("left_sum", "midpoint_sum", "trapezoid_rule", "simpson_rule")


def discounted(t):
    return 120_000 * np.exp(-0.04 * t)


def by_loop(rule, f, a, b, n):
    """The checks' own rules, written as explicit loops over the slices."""
    h = (b - a) / n
    total = 0.0
    if rule == "simpson_rule":
        for i in range(0, n, 2):
            t = a + i * h
            total += h / 3 * (f(t) + 4 * f(t + h) + f(t + 2 * h))
        return total
    for i in range(n):
        t = a + i * h
        total += h * {"left_sum": f(t), "midpoint_sum": f(t + h / 2), "trapezoid_rule": (f(t) + f(t + h)) / 2}[rule]
    return total


def exact_pv(income, rate, years):
    if rate == 0:
        return float(Decimal(income) * Decimal(years))
    r = Decimal(rate)
    return float(Decimal(income) * (1 - (-r * Decimal(years)).exp()) / r)


@check(
    "Each rule reads the function where it should",
    concept="calc.numerical_integration",
    feedback="Left: each slice at its left end. Midpoint: at its centre. Trapezoid: the average of its two ends. "
    "Simpson: pairs of slices weighted 1, 4, 1, which over the whole interval gives 1, 4, 2, 4, ..., 4, 1 times "
    "h / 3. Each result is compared with the same rule written as a loop.",
)
def formulas(s):
    for rule in RULES:
        expect.close(s.call(rule, discounted, 0.0, 10.0, 10), by_loop(rule, discounted, 0.0, 10.0, 10), kind="closed_form",
                     what=f"{rule}(discounted income, 0, 10, 10)")
        expect.close(s.call(rule, np.sin, 0.5, 2.0, 6), by_loop(rule, np.sin, 0.5, 2.0, 6), kind="closed_form",
                     what=f"{rule}(np.sin, 0.5, 2.0, 6)")


@check(
    "The trapezoid rule is exact for a straight line, Simpson's rule for a cubic",
    concept="calc.integral",
    feedback="A trapezoid fits a straight line exactly, so for a linear rate the trapezoid rule has no error at all. "
    "Simpson's parabolas are exact for any polynomial up to a cubic. If either is off on these, its weights are "
    "wrong.",
)
def exact_cases(s):
    line = lambda t: 0.03 + 0.002 * t
    expect.close(s.call("trapezoid_rule", line, 0.0, 5.0, 3), 0.03 * 5 + 0.001 * 25, kind="closed_form",
                 what="trapezoid_rule(lambda t: 0.03 + 0.002 * t, 0, 5, 3)")
    cubic = lambda t: t**3 - 2 * t + 1
    expect.close(s.call("simpson_rule", cubic, 0.0, 3.0, 2), 81 / 4 - 9 + 3, kind="closed_form",
                 what="simpson_rule(lambda t: t**3 - 2*t + 1, 0, 3, 2)")


@check(
    "Doubling the slices divides each error by its own power of two",
    category="numerical",
    concept="calc.numerical_integration",
    feedback="Against the exact integral of the discounted income, going from 10 to 20 slices should divide the left "
    "sum's error by about 2, the midpoint's and the trapezoid's by about 4, and Simpson's by about 16: their errors "
    "are proportional to h, h squared, h squared and h to the fourth.",
)
def orders(s):
    truth = exact_pv(120_000, 0.04, 10)
    for rule, low, high in [("left_sum", 1.9, 2.1), ("midpoint_sum", 3.9, 4.1), ("trapezoid_rule", 3.9, 4.1), ("simpson_rule", 15.0, 17.0)]:
        errors = [abs(s.call(rule, discounted, 0.0, 10.0, n) - truth) for n in (10, 20)]
        ratio = errors[0] / errors[1]
        expect.true(low < ratio < high, f"Doubling the slices divided the error of `{rule}` by {ratio:.2f}, not about {(low + high) / 2:g}.")


@check(
    "simpson_rule refuses an odd number of slices",
    category="edge",
    concept="calc.numerical_integration",
    feedback="Simpson's rule fits a parabola to each pair of slices, so the slices must come in pairs. Raise "
    "`ValueError` for an odd n rather than drop or double-count a slice.",
)
def odd(s):
    expect.raises(ValueError, s.fn("simpson_rule"), discounted, 0.0, 10.0, 7, what="simpson_rule(f, 0, 10, 7)")


@check(
    "pv_constant_income: ten years of GBP 120,000 at 4%",
    concept="calc.fundamental_theorem",
    feedback="An antiderivative of e to the -rt is -e to the -rt / r, so the integral of income times e to the -rt "
    "from 0 to T is income (1 - e to the -rT) / r. It must agree with `quad` and with the exact formula.",
)
def pv(s):
    got = s.call("pv_constant_income", 120_000, 0.04, 10)
    expect.close(got, exact_pv(120_000, 0.04, 10), kind="closed_form", what="pv_constant_income(120_000, 0.04, 10)")
    expect.close(got, quad(discounted, 0, 10)[0], kind="numerical", what="pv_constant_income(120_000, 0.04, 10) against quad")
    expect.close(s.call("pv_constant_income", 45_000, 0.0825, 25), exact_pv(45_000, 0.0825, 25), kind="closed_form",
                 what="pv_constant_income(45_000, 0.0825, 25)")


@check(
    "At 0% the present value is the plain total, and near 0% it stays accurate",
    category="edge",
    concept="calc.exp_log",
    feedback="At a 0% rate the formula is 0/0, and its limit is income times years: nothing is discounted. Near 0%, "
    "1 - e to the -rT is a difference of nearly equal numbers; `-np.expm1(-r * T)` computes it without the "
    "cancellation.",
)
def zero_rate(s):
    expect.close(s.call("pv_constant_income", 120_000, 0.0, 10), 1_200_000.0, kind="closed_form",
                 what="pv_constant_income(120_000, 0.0, 10)")
    for rate in (1e-12, -1e-12, 1e-9):
        expect.close(s.call("pv_constant_income", 120_000, rate, 10), exact_pv(120_000, rate, 10), kind="closed_form",
                     what=f"pv_constant_income(120_000, {rate}, 10)")


@check(
    "Negative rates and short horizons",
    category="edge",
    concept="calc.integral",
    feedback="The same antiderivative holds for any rate: at a negative rate, money later is worth more than money "
    "now, so the present value exceeds the plain total.",
)
def other(s):
    for args in [(120_000, -0.005, 10), (60_000, 0.05, 0.25)]:
        expect.close(s.call("pv_constant_income", *args), exact_pv(*args), kind="closed_form", what=f"pv_constant_income{args}")


@check(
    "The rules are built by hand",
    category="quality",
    concept="calc.numerical_integration",
    feedback="The point is to see what the library rules do. Use NumPy arithmetic and sums, and leave "
    "`np.trapezoid` and `scipy.integrate` for the next tasks.",
)
def by_hand(s):
    banned = {"trapezoid", "trapz", "simpson", "quad", "cumulative_trapezoid", "romb", "fixed_quad"}
    for rule in RULES:
        node = s.function_node(rule)
        expect.true(node is not None, f"I could not find a function called `{rule}`.")
        # Library attributes (np.trapezoid, integrate.quad) and calls of imported names (quad(...)); a local
        # variable that happens to be called `trapezoid` or `simpson` is fine.
        used = sorted({n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute) and n.attr in banned}
                      | {n.func.id for n in ast.walk(node)
                         if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in banned})
        expect.true(not used, f"`{rule}` uses the library's {', '.join(used)}. Write the rule with NumPy arithmetic instead.")
