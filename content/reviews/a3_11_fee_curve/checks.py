from qcheck import check, expect

FLAT = (
    "Outside the agreed points the fee is held at the nearest agreed fee: 80 below 5 million, 45 above 50 "
    "million. Continuing the last straight line, `fill_value=\"extrapolate\"`, invents fees nobody agreed."
)


@check(
    "Between agreed points the fee falls in a straight line",
    concept="ds.scipy_interpolate",
    feedback="7.5 million is half way from 5 to 10 million, so its fee is half way from 80 to 70.",
)
def inside(s):
    s.expect_call("sliding_fee_bps", 7.5, returns=75.0, tol=1e-9)
    s.expect_call("sliding_fee_bps", 40.0, returns=49.0, tol=1e-9)


@check("An agreed point returns its own fee", concept="ds.scipy_interpolate")
def on_points(s):
    s.expect_call("sliding_fee_bps", 25, returns=55.0, tol=1e-9)
    s.expect_call("sliding_fee_bps", 50, returns=45.0, tol=1e-9)


@check("Above 50 million the fee stays at 45", category="edge", concept="ds.scipy_interpolate", feedback=FLAT)
def above(s):
    s.expect_call("sliding_fee_bps", 100.0, returns=45.0, tol=1e-9)
    s.expect_call("sliding_fee_bps", 400.0, returns=45.0, tol=1e-9)


@check("Below 5 million the fee stays at 80", category="edge", concept="ds.scipy_interpolate", feedback=FLAT)
def below(s):
    s.expect_call("sliding_fee_bps", 1.2, returns=80.0, tol=1e-9)


@check("The fee is returned as a float", category="quality", concept="ds.scipy_interpolate",
       feedback="`interp1d` returns a zero-dimensional array; `float(...)` turns it into a plain number.")
def is_float(s):
    expect.is_type(s.call("sliding_fee_bps", 12.0), float, what="sliding_fee_bps(12.0)")
