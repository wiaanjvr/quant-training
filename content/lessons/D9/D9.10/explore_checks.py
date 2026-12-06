from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_psi')
    expect.close(got, 0.16945957207744072, tol=1e-8, what='observed_psi')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_metric_decay')
    expect.close(got, 0.050000000000000044, tol=1e-8, what='observed_metric_decay')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_action')
    expect.equal(got, 'investigate', what='observed_action')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_requires_labels')
    expect.equal(got, False, what='observed_requires_labels')
