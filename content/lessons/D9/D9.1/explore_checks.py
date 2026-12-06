from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_long_return')
    expect.close(got, 0.02, tol=1e-8, what='observed_long_return')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_short_return')
    expect.close(got, -0.015, tol=1e-8, what='observed_short_return')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_gross_spread')
    expect.close(got, 0.035, tol=1e-8, what='observed_gross_spread')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_net_spread')
    expect.close(got, 0.031000000000000003, tol=1e-8, what='observed_net_spread')
