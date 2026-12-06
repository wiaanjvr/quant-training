from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_mean')
    expect.close(got, 0.065, tol=1e-8, what='observed_mean')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_largest')
    expect.close(got, 0.09000000000000002, tol=1e-8, what='observed_largest')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_mean_gradient')
    expect.close(got, -0.10000000000000006, tol=1e-8, what='observed_mean_gradient')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_kind')
    expect.equal(got, 'mse', what='observed_kind')
