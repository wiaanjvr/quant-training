from qcheck import check


def reference(n, p, face, px, re, rd, t):
    e, d = n * p, face * px / 100
    return (e * re + d * rd * (1 - t)) / (e + d)


@check(
    "Naledi's property company, with bonds at 88.50",
    concept="val.capital_structure_weights",
    feedback="The debt's weight uses what the bonds are worth today, face value times price over 100, not their "
    "face value. Equity is shares times price.",
)
def property_company(s):
    s.expect_call("wacc_market_debt", 120.0, 4.10, 300.0, 88.50, 0.088, 0.064, 0.25,
                  returns=reference(120.0, 4.10, 300.0, 88.50, 0.088, 0.064, 0.25), rel=1e-12)


@check("Bonds at par weigh their face value", category="edge", concept="val.wacc")
def at_par(s):
    s.expect_call("wacc_market_debt", 50.0, 10.0, 250.0, 100.0, 0.10, 0.06, 0.27,
                  returns=(500 * 0.10 + 250 * 0.06 * 0.73) / 750, rel=1e-12)


@check(
    "No debt: the WACC is the cost of equity",
    category="edge",
    concept="val.wacc",
    feedback="With no debt, the equity weight is one and the debt term vanishes.",
)
def no_debt(s):
    s.expect_call("wacc_market_debt", 80.0, 12.5, 0.0, 95.0, 0.095, 0.07, 0.25, returns=0.095, rel=1e-12)
