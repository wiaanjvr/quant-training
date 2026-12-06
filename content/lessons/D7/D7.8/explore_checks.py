from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_states')
    expect.equal(got, [0.09966799462495582, -0.11968910624145654, 0.20145507217497344], what='observed_states')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_final')
    expect.close(got, 0.20145507217497344, tol=1e-8, what='observed_final')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_maximum')
    expect.close(got, 0.20145507217497344, tol=1e-8, what='observed_maximum')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_steps')
    expect.close(got, 3, tol=1e-8, what='observed_steps')
