from qcheck import check, expect


@check(
    "The sponsor's 12 times EBITDA",
    concept="val.terminal_sanity",
    feedback="Set the multiple's terminal value equal to the perpetuity's and solve for g: "
    "(rate x TV - FCFF) / (TV + FCFF).",
)
def sponsor(s):
    tv = 12 * 40.0
    s.expect_call("growth_in_multiple", 12.0, 40.0, 22.0, 0.10, returns=(0.10 * tv - 22.0) / (tv + 22.0), rel=1e-12)


@check(
    "The multiple that 2.5% growth justifies",
    concept="val.exit_multiple",
    feedback="Grow the final free cash flow once, divide by rate minus growth, then divide by the final EBITDA.",
)
def sober(s):
    s.expect_call("multiple_for_growth", 0.025, 40.0, 22.0, 0.10, returns=22.0 * 1.025 / 0.075 / 40.0, rel=1e-12)


@check(
    "The two functions invert each other",
    category="numerical",
    concept="val.terminal_sanity",
    feedback="A multiple translated into growth and back must return the same multiple.",
)
def round_trip(s):
    g = s.call("growth_in_multiple", 9.5, 61.0, 30.0, 0.085)
    back = s.call("multiple_for_growth", g, 61.0, 30.0, 0.085)
    expect.close(back, 9.5, rel=1e-12, what="multiple_for_growth(growth_in_multiple(9.5, ...), ...)")


@check("Growth at or above the rate is refused", category="edge", concept="val.exit_multiple")
def refuses(s):
    expect.raises(ValueError, s.fn("multiple_for_growth"), 0.10, 40.0, 22.0, 0.10, what="multiple_for_growth(0.10, 40.0, 22.0, 0.10)")
