from qcheck import check, expect


@check("The adviser's model implies about 11 times EBITDA", concept="val.terminal_sanity",
       feedback="The terminal value is next year's FCFF over (WACC minus growth); the multiple divides it by the last year's EBITDA.")
def adviser(s):
    s.expect_call("implied_exit_multiple", 9.4, 14.2, 0.09, 0.03, returns=9.4 / 0.06 / 14.2, rel=1e-9)


@check("A lower WACC implies a higher multiple", category="edge", concept="val.terminal_sanity")
def lower_wacc(s):
    s.expect_call("implied_exit_multiple", 50.0, 80.0, 0.07, 0.025, returns=50.0 / 0.045 / 80.0, rel=1e-9)


@check("A WACC at or below growth is refused", category="edge", concept="val.terminal_sanity",
       feedback="When the WACC is not above growth, the perpetuity has no finite value: raise ValueError rather than return a number.")
def guard(s):
    expect.raises(ValueError, s.fn("implied_exit_multiple"), 9.4, 14.2, 0.03, 0.03, what="implied_exit_multiple(9.4, 14.2, 0.03, 0.03)")
    expect.raises(ValueError, s.fn("implied_exit_multiple"), 9.4, 14.2, 0.02, 0.03, what="implied_exit_multiple(9.4, 14.2, 0.02, 0.03)")
