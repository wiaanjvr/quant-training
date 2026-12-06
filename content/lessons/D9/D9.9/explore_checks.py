from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_weights')
    expect.equal(got, [0.3383333333333334, 0.6616666666666666], what='observed_weights')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_maximum_weight')
    expect.close(got, 0.6616666666666666, tol=1e-8, what='observed_maximum_weight')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_forecast_weight')
    expect.close(got, 0.5, tol=1e-8, what='observed_forecast_weight')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_neutral_weight')
    expect.close(got, 0.5, tol=1e-8, what='observed_neutral_weight')
