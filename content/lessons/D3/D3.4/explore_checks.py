from qcheck import check, expect

@check('Average 0.2, 0.7 and 0.9.', id="e1", concept='ml.random_forest')
def e1(s):
    got=s.var('forest_probability')
    expect.close(float(got), 0.6, rel=1e-5, tol=1e-5, what='forest_probability')

@check('Apply the 0.5 threshold.', id="e2", concept='ml.oob_error')
def e2(s):
    got=s.var('forest_class')
    expect.equal(got, 1, what='forest_class')

@check('Ordinary bootstrap is not company-grouped.', id="e3", concept='ml.impurity_importance')
def e3(s):
    got=s.var('oob_company_grouped')
    expect.true(got is False, "Apply the concept to set oob_company_grouped.")
