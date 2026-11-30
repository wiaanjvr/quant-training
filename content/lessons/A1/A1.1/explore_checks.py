from qcheck import check, expect


@check("annual_rate changed to 0.12")
def e1(s):
    expect.close(s.var("annual_rate"), 0.12, what="annual_rate")


@check("drift shows the float error")
def e2(s):
    drift = s.var("drift")
    expect.true(isinstance(drift, float) and 0 < abs(drift) < 1e-12, "drift should be 0.1 + 0.2 - 0.3")


@check("round_trip is the compounded return")
def e3(s):
    expect.close(s.var("round_trip"), -0.25, tol=1e-9, what="round_trip")
