from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_importance')
    expect.equal(got, [0.04999999999999999, 0.2, -0.020000000000000018], what='observed_importance')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_ranking')
    expect.equal(got, [1, 0, 2], what='observed_ranking')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_mean_importance')
    expect.close(got, 0.07666666666666666, tol=1e-8, what='observed_mean_importance')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_largest')
    expect.close(got, 0.2, tol=1e-8, what='observed_largest')
