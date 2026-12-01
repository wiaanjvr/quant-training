from qcheck import CheckFailed, check, expect

BKL_E = 82.56 * 23.4896
BKL_D = 64.45 + 376.22


def ref_wacc(e, d, re, rd, t):
    return (e * re + d * rd * (1 - t)) / (e + d)


def weights_of(s, *args, what):
    out = s.call("capital_weights", *args)
    if not isinstance(out, tuple) or len(out) != 2:
        raise CheckFailed(f"`{what}` should return a tuple of two weights, but it returned {out!r}.")
    return out


@check(
    "capital_weights: BKL's market weights",
    concept="val.capital_structure_weights",
    feedback="Each weight is that source's value divided by the total of the two values.",
)
def bkl_weights(s):
    w_e, w_d = weights_of(s, BKL_E, BKL_D, what="capital_weights(1939.30, 440.67)")
    expect.close(w_e, BKL_E / (BKL_E + BKL_D), rel=1e-12, what="capital_weights(1939.30, 440.67)[0]")
    expect.close(w_d, BKL_D / (BKL_E + BKL_D), rel=1e-12, what="capital_weights(1939.30, 440.67)[1]")


@check("The weights sum to one", category="numerical", concept="fin.portfolio_weights")
def sum_to_one(s):
    w_e, w_d = weights_of(s, 123.4, 567.8, what="capital_weights(123.4, 567.8)")
    expect.close(w_e + w_d, 1.0, rel=1e-12, what="sum of capital_weights(123.4, 567.8)")


@check(
    "capital_weights refuses impossible values",
    category="edge",
    concept="val.capital_structure_weights",
    feedback="A company with no positive equity value, or with negative debt, has no meaningful weights. Check "
    "before dividing.",
)
def weight_guard(s):
    fn = s.fn("capital_weights")
    expect.raises(ValueError, fn, 0.0, 100.0, what="capital_weights(0.0, 100.0)")
    expect.raises(ValueError, fn, 100.0, -5.0, what="capital_weights(100.0, -5.0)")


@check(
    "wacc: Blackwater Logistics",
    concept="val.wacc",
    feedback="Weight the cost of equity by the equity weight and the after-tax cost of debt by the debt weight. "
    "Only interest is deductible, so (1 - tax_rate) multiplies the debt term alone.",
)
def bkl_wacc(s):
    expected = ref_wacc(BKL_E, BKL_D, 0.15897, 0.10814, 0.26494)
    got = s.call("wacc", BKL_E, BKL_D, 0.15897, 0.10814, 0.26494)
    expect.close(got, expected, kind="closed_form", what="wacc(1939.30, 440.67, 0.15897, 0.10814, 0.26494)")


@check("With no debt the WACC is the cost of equity", category="edge", concept="val.wacc")
def no_debt(s):
    s.expect_call("wacc", 500.0, 0.0, 0.11, 0.07, 0.25, returns=0.11, rel=1e-12)


@check(
    "The tax shield is worth the debt weight times the cost of debt times the tax rate",
    category="numerical",
    concept="val.cost_of_debt",
    feedback="Lowering the tax rate to zero should raise the WACC by exactly w_d x r_D x t. If it changes by more, "
    "the tax rate is reaching the equity term too; if it does not change at all, the shield is missing.",
)
def tax_shield(s):
    with_tax = s.call("wacc", 600.0, 400.0, 0.12, 0.07, 0.25)
    no_tax = s.call("wacc", 600.0, 400.0, 0.12, 0.07, 0.0)
    expect.close(no_tax - with_tax, 0.4 * 0.07 * 0.25, rel=1e-9, what="wacc without tax minus wacc with tax")


@check(
    "house_spread: one company in each band",
    concept="val.cost_of_debt",
    feedback="Interest cover is operating profit divided by interest expense. Compare it with the thresholds from "
    "the highest down: 6.5 for A, 4.0 for BBB, 2.0 for BB.",
)
def bands(s):
    s.expect_call("house_spread", 161.31, 22.30, returns=0.0135, rel=1e-12)
    s.expect_call("house_spread", 50.0, 10.0, returns=0.0165, rel=1e-12)
    s.expect_call("house_spread", 30.0, 10.0, returns=0.0340, rel=1e-12)
    s.expect_call("house_spread", 15.0, 10.0, returns=0.0480, rel=1e-12)


@check(
    "house_spread at the exact boundaries",
    category="edge",
    concept="fin.leverage_ratios",
    feedback="Each band includes its lower bound: a cover of exactly 6.5 is A, exactly 4.0 is BBB, exactly 2.0 is BB.",
)
def boundaries(s):
    s.expect_call("house_spread", 65.0, 10.0, returns=0.0135, rel=1e-12)
    s.expect_call("house_spread", 40.0, 10.0, returns=0.0165, rel=1e-12)
    s.expect_call("house_spread", 20.0, 10.0, returns=0.0340, rel=1e-12)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.cost_of_debt",
    feedback="Hidden cases include an operating loss and a company that pays no interest. A loss gives a negative "
    "cover, which belongs in the lowest band; no interest at all is treated as A, and must not divide by zero.",
)
def awkward_covers(s):
    s.expect_call("house_spread", -42.0, 12.0, returns=0.0480, rel=1e-12)
    s.expect_call("house_spread", 80.0, 0.0, returns=0.0135, rel=1e-12)
