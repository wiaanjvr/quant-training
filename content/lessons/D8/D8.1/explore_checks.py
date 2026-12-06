from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_return')
    expect.close(got, 1.9899999999999998, tol=1e-8, what='observed_return')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_last_reward')
    expect.close(got, -1.0, tol=1e-8, what='observed_last_reward')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_horizon')
    expect.close(got, 3, tol=1e-8, what='observed_horizon')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_terminal')
    expect.equal(got, False, what='observed_terminal')
