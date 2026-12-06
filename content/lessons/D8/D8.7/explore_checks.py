from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_drifted')
    expect.equal(got, [0.6273764258555133, 0.3726235741444867], what='observed_drifted')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_turnover')
    expect.close(got, 0.12737642585551331, tol=1e-8, what='observed_turnover')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_cost')
    expect.close(got, 0.00025475285171102665, tol=1e-8, what='observed_cost')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_net_before_drift')
    expect.close(got, -0.012254752851711024, tol=1e-8, what='observed_net_before_drift')
