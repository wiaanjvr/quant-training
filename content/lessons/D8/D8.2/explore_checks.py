from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_action_value')
    expect.close(got, 0.431, tol=1e-8, what='observed_action_value')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_immediate')
    expect.close(got, 0.026, tol=1e-8, what='observed_immediate')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_continuation')
    expect.close(got, 0.40499999999999997, tol=1e-8, what='observed_continuation')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_transitions')
    expect.close(got, 2, tol=1e-8, what='observed_transitions')
