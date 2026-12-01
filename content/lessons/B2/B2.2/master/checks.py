import numpy as np

from qcheck import check, expect

AMOUNTS = [48_000] * 6 + [1_250_000, 2_000_000]
TIMES = [0.75, 1.75, 2.75, 3.75, 4.75, 5.75, 3.5, 12.0]


def ref_pv(rate, amounts, times):
    return sum(a * (1 + rate) ** -t for a, t in zip(amounts, times))


def ref_slope(rate, amounts, times):
    """Complex-step derivative, exact to machine precision and independent of the power rule."""
    return ref_pv(complex(rate, 1e-30), amounts, times).imag / 1e-30


def ref_maturity(rate, amounts, times):
    weights = [a * (1 + rate) ** -t for a, t in zip(amounts, times)]
    return sum(w * t for w, t in zip(weights, times)) / sum(weights)


@check(
    "pv: the Pemberton-Hales' commitments at 4.2%",
    concept="calc.functions",
    feedback="Each amount A due in t years is worth A(1 + r) to the -t today, for fractional t too; the present "
    "value is the sum over the commitments.",
)
def present_value(s):
    expect.close(s.call("pv", 0.042, AMOUNTS, TIMES), ref_pv(0.042, AMOUNTS, TIMES), kind="closed_form",
                 what="pv(0.042, AMOUNTS, TIMES)")
    expect.close(s.call("pv", 0.05, np.array([100.0, 100.0]), np.array([1.0, 2.5])), ref_pv(0.05, [100.0, 100.0], [1.0, 2.5]),
                 kind="closed_form", what="pv(0.05, np.array([100.0, 100.0]), np.array([1.0, 2.5]))")


@check(
    "pv_slope: the exact derivative",
    concept="calc.differentiation_rules",
    feedback="The power rule holds for any real exponent: the derivative of (1 + r) to the -t is -t(1 + r) to the "
    "-t - 1. Multiply by each amount and add the terms (sum rule). The slope is compared with an exact reference "
    "to one part in a billion.",
)
def slope(s):
    expect.close(s.call("pv_slope", 0.042, AMOUNTS, TIMES), ref_slope(0.042, AMOUNTS, TIMES), kind="closed_form",
                 what="pv_slope(0.042, AMOUNTS, TIMES)")


@check(
    "The slope is negative and agrees with a central difference of pv",
    category="numerical",
    concept="calc.numerical_diff",
    feedback="A higher rate discounts every future amount more heavily, so the slope is negative. A central "
    "difference of your pv with h = 1e-6 is accurate to about one part in a billion here; if it disagrees with "
    "pv_slope by more than one part in a million, one of them is wrong.",
)
def agrees(s):
    fn = s.fn("pv")
    numeric = (fn(0.042 + 1e-6, AMOUNTS, TIMES) - fn(0.042 - 1e-6, AMOUNTS, TIMES)) / 2e-6
    got = s.call("pv_slope", 0.042, AMOUNTS, TIMES)
    expect.true(got < 0, f"`pv_slope(0.042, AMOUNTS, TIMES)` is {got:,.2f}; a present value falls as the rate rises.")
    expect.close(got, numeric, kind="numerical", what="pv_slope(0.042, AMOUNTS, TIMES)")


@check(
    "pv01: the rise in value for a one basis point fall",
    concept="calc.derivative",
    feedback="A basis point is 0.0001, and a fall is a change of -0.0001 in the rate. To first order the present "
    "value changes by the slope times that change: a positive number of pounds for commitments in the future.",
)
def basis_point(s):
    expect.close(s.call("pv01", 0.042, AMOUNTS, TIMES), -ref_slope(0.042, AMOUNTS, TIMES) * 1e-4, kind="closed_form",
                 what="pv01(0.042, AMOUNTS, TIMES)")


@check(
    "matching_maturity: one payment with the same value and slope",
    concept="calc.differentiation_rules",
    feedback="One payment F in T years is worth F(1 + r) to the -T, and its slope is -T / (1 + r) times that value. "
    "If both value and slope equal the commitments', T = -(1 + r) times the commitments' slope over their value.",
)
def maturity(s):
    got = s.call("matching_maturity", 0.042, AMOUNTS, TIMES)
    expect.close(got, ref_maturity(0.042, AMOUNTS, TIMES), kind="closed_form", what="matching_maturity(0.042, AMOUNTS, TIMES)")


@check(
    "A rate at or below -100% is outside the domain",
    category="edge",
    concept="calc.functions",
    feedback="At r = -1 the base 1 + r is zero and below it negative, and neither can discount anything. Raise "
    "`ValueError` there.",
)
def domain(s):
    expect.raises(ValueError, s.fn("pv"), -1.0, AMOUNTS, TIMES, what="pv(-1.0, AMOUNTS, TIMES)")
    expect.raises(ValueError, s.fn("pv_slope"), -1.5, AMOUNTS, TIMES, what="pv_slope(-1.5, AMOUNTS, TIMES)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.differentiation_rules",
    feedback="A hidden case includes a commitment due today and a schedule with a single commitment. An amount "
    "due now is worth its face whatever the rate, so it adds to the value but nothing to the slope, and a single "
    "commitment's matching maturity is its own time.",
)
def due_now(s):
    amounts, times = [500_000, 300_000, 200_000], [0.0, 2.0, 7.25]
    expect.close(s.call("pv_slope", 0.03, amounts, times), ref_slope(0.03, amounts, times), kind="closed_form", what="pv_slope(...)")
    expect.close(s.call("matching_maturity", 0.03, amounts, times), ref_maturity(0.03, amounts, times), kind="closed_form",
                 what="matching_maturity(...)")
    expect.close(s.call("matching_maturity", 0.055, [750_000], [6.4]), 6.4, kind="closed_form", what="matching_maturity(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.functions",
    feedback="A hidden case discounts at a negative rate, which is inside the domain: money set aside then needs "
    "to be more than the commitment. Only rates at or below -1 are excluded.",
)
def negative_rate(s):
    expect.close(s.call("pv", -0.0025, AMOUNTS, TIMES), ref_pv(-0.0025, AMOUNTS, TIMES), kind="closed_form", what="pv(...)")
    expect.close(s.call("pv01", -0.0025, AMOUNTS, TIMES), -ref_slope(-0.0025, AMOUNTS, TIMES) * 1e-4, kind="closed_form",
                 what="pv01(...)")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="calc.derivative",
    feedback="A hidden case has commitments forty to a hundred years away at a high rate, where the present "
    "value curves strongly. The exact derivative is accurate to one part in a billion there; a finite-difference "
    "estimate with an ordinary step is not.",
)
def distant(s):
    amounts, times = [1_000_000, 5_000_000, 20_000_000], [40.0, 60.5, 100.0]
    expect.close(s.call("pv_slope", 0.12, amounts, times), ref_slope(0.12, amounts, times), kind="closed_form", what="pv_slope(...)")
    expect.close(s.call("matching_maturity", 0.12, amounts, times), ref_maturity(0.12, amounts, times), kind="closed_form",
                 what="matching_maturity(...)")


@check(
    "pv_slope is the derivative itself, not a finite difference of pv",
    category="quality",
    concept="calc.differentiation_rules",
    feedback="The brief asks for the exact derivative. Differentiate each term with the power rule and add them; "
    "use a finite difference of `pv` to check the formula while you work, not as the answer.",
)
def derived(s):
    expect.true(s.function_node("pv_slope") is not None, "I could not find a function called `pv_slope`.")
    for name in ("pv", "central_difference", "forward_difference"):
        expect.true(not s.uses_call(name, within="pv_slope"),
                    f"`pv_slope` calls `{name}`: it estimates the slope from values of the present value instead of "
                    "computing the derivative.")
