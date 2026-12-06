from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_weights')
    expect.equal(got, [0.49590163930428655, 0.49590163930428655, 0.00819672139142704], what='observed_weights')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_blended')
    expect.equal(got, [0.11000000000000001, 0.19090163935305698], what='observed_blended')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_rmse')
    expect.close(got, 0.0006375553007312438, tol=1e-8, what='observed_rmse')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_errors')
    expect.equal(got, [0.00010000000000000005, 0.00010000000000000005, 0.006049999999999999], what='observed_errors')
