from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_weights')
    expect.equal(got, [0.16, -0.01666666666666667], what='observed_weights')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_mean_advantage')
    expect.close(got, 0.14999999999999997, tol=1e-8, what='observed_mean_advantage')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_absolute_scale')
    expect.close(got, 0.08833333333333333, tol=1e-8, what='observed_absolute_scale')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_steps')
    expect.close(got, 2, tol=1e-8, what='observed_steps')
