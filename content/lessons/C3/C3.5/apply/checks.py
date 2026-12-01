from qcheck import check, expect

NOPAT, DA, CAPEX, DNWC, G, W = 164.33, 81.38, 109.78, 9.96, 0.05, 0.144


def vd_ref(nopat_next, g, ronic, w):
    """Independent route: reinvest g / RONIC of NOPAT each year and sum the free cash flows."""
    fcf_first = nopat_next * (1 - g / ronic)
    total, term = 0.0, fcf_first / (1 + w)
    for _ in range(20000):
        total += term
        term *= (1 + g) / (1 + w)
    return total                      # value at the end of the forecast


@check(
    "value_driver_terminal: BKL with new capital earning the WACC",
    concept="val.terminal_sanity",
    feedback="Free cash flow is NOPAT less the reinvestment growth requires, a share g / RONIC of NOPAT; the terminal "
    "value is that free cash flow over WACC minus growth.",
)
def at_wacc(s):
    nopat_next = NOPAT * 1.05
    got = s.call("value_driver_terminal", nopat_next, G, W, W)
    expect.close(got, vd_ref(nopat_next, G, W, W), rel=1e-9, what="value_driver_terminal(172.55, 0.05, 0.144, 0.144)")


@check("value_driver_terminal: new capital earning BKL's FY2025 ROIC", concept="fin.roic")
def at_roic(s):
    nopat_next = NOPAT * 1.05
    got = s.call("value_driver_terminal", nopat_next, G, 0.121, W)
    expect.close(got, vd_ref(nopat_next, G, 0.121, W), rel=1e-9, what="value_driver_terminal(172.55, 0.05, 0.121, 0.144)")


@check(
    "Growth earning the WACC adds no value",
    category="numerical",
    concept="fin.capital_allocation",
    feedback="When RONIC equals the WACC the formula simplifies to NOPAT over the WACC: the growth rate should drop "
    "out entirely for a given next-year NOPAT.",
)
def neutral(s):
    for g in (0.0, 0.03, 0.08):
        got = s.call("value_driver_terminal", 100.0, g, 0.11, 0.11)
        expect.close(got, 100.0 / 0.11, rel=1e-9, what=f"value_driver_terminal(100.0, {g}, 0.11, 0.11)")


@check(
    "Impossible terminal assumptions raise ValueError",
    category="edge",
    concept="val.terminal_growth",
    feedback="Growth at or above the WACC has no finite value; a non-positive return on new capital cannot fund "
    "growth; and growth above RONIC would need more than the whole NOPAT reinvested every year.",
)
def vd_guards(s):
    fn = s.fn("value_driver_terminal")
    expect.raises(ValueError, fn, 100.0, 0.144, 0.2, 0.144, what="value_driver_terminal(100.0, 0.144, 0.2, 0.144)")
    expect.raises(ValueError, fn, 100.0, 0.05, 0.0, 0.144, what="value_driver_terminal(100.0, 0.05, 0.0, 0.144)")
    expect.raises(ValueError, fn, 100.0, 0.08, 0.06, 0.144, what="value_driver_terminal(100.0, 0.08, 0.06, 0.144)")


@check(
    "implied_ronic: BKL's base case",
    concept="val.terminal_sanity",
    feedback="Net reinvestment is capex less D&A plus the increase in NWC. Divide it by NOPAT for the reinvestment "
    "rate, and divide growth by that rate.",
)
def bkl_ronic(s):
    expected = G / ((CAPEX - DA + DNWC) / NOPAT)
    s.expect_call("implied_ronic", NOPAT, DA, CAPEX, DNWC, G, returns=expected, rel=1e-12)


@check(
    "At the implied return, the value-driver formula is the simple perpetuity",
    category="numerical",
    concept="val.terminal_growth",
    feedback="With RONIC set to what the final year implies, NOPAT x (1 - g / RONIC) is exactly the final year's "
    "FCFF, so both formulas must agree. If they do not, one of your functions has a different reinvestment.",
)
def consistency(s):
    ronic = s.call("implied_ronic", NOPAT, DA, CAPEX, DNWC, G)
    vd = s.call("value_driver_terminal", NOPAT * (1 + G), G, ronic, W)
    fcff = NOPAT - (CAPEX - DA + DNWC)
    expect.close(vd, fcff * (1 + G) / (W - G), rel=1e-9, what="value_driver_terminal at the implied RONIC")


@check(
    "implied_ronic refuses growth without reinvestment",
    category="edge",
    concept="val.terminal_sanity",
    feedback="Growth with no net reinvestment implies an infinite return on new capital, and growth with negative "
    "reinvestment a negative one. Neither is an answer to report: raise ValueError.",
)
def ronic_guard(s):
    fn = s.fn("implied_ronic")
    expect.raises(ValueError, fn, 100.0, 20.0, 20.0, 0.0, 0.04, what="implied_ronic(100.0, 20.0, 20.0, 0.0, 0.04)")
    expect.raises(ValueError, fn, 100.0, 30.0, 20.0, 2.0, 0.04, what="implied_ronic(100.0, 30.0, 20.0, 2.0, 0.04)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.terminal_sanity",
    feedback="A hidden case is a shrinking business: negative growth, and capital released as it shrinks (negative "
    "net reinvestment). Both signs agree, so the implied return is positive and must be reported.",
)
def shrinking(s):
    s.expect_call("implied_ronic", 80.0, 30.0, 22.0, -2.0, -0.02, returns=-0.02 / ((22.0 - 30.0 - 2.0) / 80.0), rel=1e-12)
