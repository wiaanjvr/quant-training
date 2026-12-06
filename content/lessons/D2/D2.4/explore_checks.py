from qcheck import check, expect

@check('Add X squared sum 2 and lambda 2.', id="e1", concept='ml.ridge')
def e1(s):
    got=s.var('ridge_denominator')
    expect.close(float(got), 4.0, rel=1e-5, tol=1e-5, what='ridge_denominator')

@check('Divide numerator 4 by denominator 4.', id="e2", concept='ml.regularisation_path')
def e2(s):
    got=s.var('ridge_coefficient')
    expect.close(float(got), 1.0, rel=1e-5, tol=1e-5, what='ridge_coefficient')

@check('Do not normally penalise the intercept.', id="e3", concept='ml.ridge_bayes')
def e3(s):
    got=s.var('intercept_penalised')
    expect.true(got is False, "Apply the concept to set intercept_penalised.")
