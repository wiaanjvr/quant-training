from qcheck import check, expect


@check("shift set to four points")
def e1(s):
    expect.close(s.var("shift"), 0.04, tol=1e-12, what="shift")


@check("zero_duration computed")
def e2(s):
    expect.close(s.var("zero_duration"), 30.0, tol=1e-9, what="zero_duration")


@check("ladder_dv01 computed")
def e3(s):
    expect.close(s.var("ladder_dv01"), 467.2259, tol=0.01, what="ladder_dv01")


@check("settle moved a year on")
def e4(s):
    expect.true(s.var("settle") == "2027-10-29", 'Set settle = "2027-10-29" and run again.')
