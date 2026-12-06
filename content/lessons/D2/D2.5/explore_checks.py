from qcheck import check, expect

@check('Subtract threshold 0.5 from correlation 2.0.', id="e1", concept='ml.lasso')
def e1(s):
    got=s.var('soft_thresholded_signal')
    expect.close(float(got), 1.5, rel=1e-5, tol=1e-5, what='soft_thresholded_signal')

@check('Set sub-threshold coefficients to zero.', id="e2", concept='ml.elastic_net')
def e2(s):
    got=s.var('lasso_zero')
    expect.close(float(got), 0.0, rel=1e-5, tol=1e-5, what='lasso_zero')

@check('One lasso fit does not prove stability.', id="e3", concept='ml.selection_stability')
def e3(s):
    got=s.var('selection_stable')
    expect.true(got is False, "Apply the concept to set selection_stable.")
