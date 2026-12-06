from qcheck import check, expect

@check('Encode Utility against Industrial.', id="e1", concept='ml.design_matrix')
def e1(s):
    got=s.var('utility_indicator')
    expect.equal(got, 1, what='utility_indicator')

@check('Multiply debt 1.5 by the sector indicator.', id="e2", concept='ml.inference_vs_prediction')
def e2(s):
    got=s.var('debt_utility_interaction')
    expect.close(float(got), 1.5, rel=1e-5, tol=1e-5, what='debt_utility_interaction')

@check('A two-level factor needs one indicator with an intercept.', id="e3", concept='ml.omitted_variables')
def e3(s):
    got=s.var('reference_dummy_count')
    expect.equal(got, 1, what='reference_dummy_count')
