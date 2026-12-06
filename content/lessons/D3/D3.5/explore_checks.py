from qcheck import check, expect

@check('Compute the positive binary residual.', id="e1", concept='ml.gradient_boosting')
def e1(s):
    got=s.var('residual')
    expect.close(float(got), 0.4, rel=1e-5, tol=1e-5, what='residual')

@check('Apply learning rate 0.1.', id="e2", concept='ml.shrinkage_early_stopping')
def e2(s):
    got=s.var('shrunk_update')
    expect.close(float(got), 0.04, rel=1e-5, tol=1e-5, what='shrunk_update')

@check('Add the update to 0.6.', id="e3", concept='ml.shrinkage_early_stopping')
def e3(s):
    got=s.var('updated_score')
    expect.close(float(got), 0.64, rel=1e-5, tol=1e-5, what='updated_score')
