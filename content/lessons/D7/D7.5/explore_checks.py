from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_parameter')
    expect.close(got, 0.4900000005, tol=1e-8, what='observed_parameter')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_first_moment')
    expect.close(got, 0.019999999999999997, tol=1e-8, what='observed_first_moment')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_second_moment')
    expect.close(got, 4.0000000000000044e-05, tol=1e-8, what='observed_second_moment')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_normalised_step')
    expect.close(got, 0.009999999500000023, tol=1e-8, what='observed_normalised_step')
