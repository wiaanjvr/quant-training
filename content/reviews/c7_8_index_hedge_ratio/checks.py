from qcheck import check, expect


@check("The family's hedge", concept="deriv.delta_gamma",
       feedback="The calls behave like contracts x multiplier x delta index units; hold the negative of that.")
def hedge(s):
    s.expect_call("hedge_units", 250, 10, 0.62, returns=-1550.0, tol=1e-9)
    s.expect_call("hedge_units", 40, 100, -0.3, returns=1200.0, tol=1e-9)


@check("Delta after a move", concept="deriv.delta_gamma",
       feedback="Gamma is the change in delta per point: new delta = delta + gamma x move.")
def after(s):
    s.expect_call("delta_after_move", 0.62, 0.0011, 0.02 * 1139.57, returns=0.62 + 0.0011 * 0.02 * 1139.57, tol=1e-12)


@check("No gamma, no drift in the hedge", category="edge", concept="deriv.delta_gamma",
       feedback="With zero gamma the delta stays where it was, whatever the move.")
def flat(s):
    s.expect_call("delta_after_move", 0.5, 0.0, 300.0, returns=0.5, tol=1e-12)
