from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_best_epoch')
    expect.close(got, 3, tol=1e-8, what='observed_best_epoch')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_best_validation')
    expect.close(got, 0.5, tol=1e-8, what='observed_best_validation')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_weight_norm')
    expect.close(got, 0.37416573867739417, tol=1e-8, what='observed_weight_norm')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_retained_fraction')
    expect.close(got, 0.8, tol=1e-8, what='observed_retained_fraction')
