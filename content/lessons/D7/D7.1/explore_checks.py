from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_logit')
    expect.close(got, 0.45999999999999996, tol=1e-8, what='observed_logit')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_output')
    expect.close(got, 0.45999999999999996, tol=1e-8, what='observed_output')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_class')
    expect.close(got, 1, tol=1e-8, what='observed_class')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_threshold_margin')
    expect.close(got, 0.45999999999999996, tol=1e-8, what='observed_threshold_margin')
