from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_true_positive')
    expect.close(got, 2, tol=1e-8, what='observed_true_positive')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_false_positive')
    expect.close(got, 0, tol=1e-8, what='observed_false_positive')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_false_negative')
    expect.close(got, 0, tol=1e-8, what='observed_false_negative')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_true_negative')
    expect.close(got, 2, tol=1e-8, what='observed_true_negative')
