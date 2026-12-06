from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_target')
    expect.close(got, 1.54, tol=1e-8, what='observed_target')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_td_error')
    expect.close(got, 0.54, tol=1e-8, what='observed_td_error')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_updated')
    expect.close(got, 1.108, tol=1e-8, what='observed_updated')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_bootstrap')
    expect.close(got, 1.14, tol=1e-8, what='observed_bootstrap')
