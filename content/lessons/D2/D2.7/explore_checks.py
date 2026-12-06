from qcheck import check, expect

@check('Combine rate 0.5 per thousand with exposure 5,000.', id="e1", concept='ml.glm')
def e1(s):
    got=s.var('expected_failures')
    expect.close(float(got), 2.5, rel=1e-5, tol=1e-5, what='expected_failures')

@check('The y log(y/mu) term is zero at y=0.', id="e2", concept='ml.poisson_regression')
def e2(s):
    got=s.var('zero_count_term')
    expect.close(float(got), 0.0, rel=1e-5, tol=1e-5, what='zero_count_term')

@check('This is an assumption to test.', id="e3", concept='ml.deviance')
def e3(s):
    got=s.var('variance_equals_mean')
    expect.true(got is True, "Apply the concept to set variance_equals_mean.")
