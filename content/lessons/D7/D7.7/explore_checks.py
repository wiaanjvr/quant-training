from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_output')
    expect.equal(got, [-1.0, -1.0, -1.0], what='observed_output')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_length')
    expect.close(got, 3, tol=1e-8, what='observed_length')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_receptive_field')
    expect.close(got, 2, tol=1e-8, what='observed_receptive_field')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_parameters')
    expect.close(got, 3, tol=1e-8, what='observed_parameters')
