from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_nominal')
    expect.close(got, 2, tol=1e-8, what='observed_nominal')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_bonferroni')
    expect.close(got, 0, tol=1e-8, what='observed_bonferroni')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_benjamini_hochberg')
    expect.close(got, 0, tol=1e-8, what='observed_benjamini_hochberg')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_expected_false')
    expect.close(got, 5.0, tol=1e-8, what='observed_expected_false')
