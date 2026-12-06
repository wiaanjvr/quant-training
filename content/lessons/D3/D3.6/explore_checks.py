from qcheck import check, expect

@check('Compute the sample regularised split gain without penalty.', id="e1", concept='ml.xgboost')
def e1(s):
    got=s.var('unregularised_gain')
    expect.close(float(got), 0.0, rel=1e-5, tol=1e-5, what='unregularised_gain')

@check('Record the observed library difference.', id="e2", concept='ml.lightgbm')
def e2(s):
    got=s.var('fold_difference')
    expect.close(float(got), 0.001, rel=1e-5, tol=1e-5, what='fold_difference')

@check('Keep folds, target and tuning budget identical.', id="e3", concept='ml.catboost')
def e3(s):
    got=s.var('same_validation_design')
    expect.true(got is True, "Apply the concept to set same_validation_design.")
