from qcheck import check, expect


@check("The face to sell", concept="deriv.duration_hedging",
       feedback="Face = 100 x position DV01 / hedge DV01 per 100.")
def face(s):
    s.expect_call("hedge_face", 3420.0, 0.0427, returns=100 * 3420.0 / 0.0427, tol=1e-6)


@check("What is left after selling", concept="deriv.duration_hedging",
       feedback="Selling face F of the hedge removes F / 100 x its DV01 per 100 from the position's DV01.")
def residual(s):
    s.expect_call("residual_dv01", 3420.0, 0.0427, 7_000_000.0, returns=3420.0 - 70_000 * 0.0427, tol=1e-9)


@check("The exact hedge leaves nothing", category="edge", concept="deriv.duration_hedging",
       feedback="Selling exactly hedge_face leaves a DV01 of zero (to rounding).")
def exact(s):
    face = 100 * 3420.0 / 0.0427
    s.expect_call("residual_dv01", 3420.0, 0.0427, face, returns=0.0, tol=1e-9)
