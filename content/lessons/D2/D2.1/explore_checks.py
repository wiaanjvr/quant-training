from qcheck import check, expect

@check('Fit y=1+2x.', id="e1", concept='ml.normal_equations')
def e1(s):
    got=s.var('slope')
    expect.close(float(got), 2.0, rel=1e-5, tol=1e-5, what='slope')

@check('Recover the intercept.', id="e2", concept='ml.gd_regression')
def e2(s):
    got=s.var('intercept')
    expect.close(float(got), 1.0, rel=1e-5, tol=1e-5, what='intercept')

@check('Evaluate without treating it as a guarantee.', id="e3", concept='ml.regression_metrics')
def e3(s):
    got=s.var('prediction_at_five')
    expect.close(float(got), 11.0, rel=1e-5, tol=1e-5, what='prediction_at_five')
