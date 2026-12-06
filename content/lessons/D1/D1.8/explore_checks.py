from qcheck import check, expect

@check('Calculate the winning inner mean.', id="e1", concept='ml.grid_random_search')
def e1(s):
    got=s.var('inner_best_mean')
    expect.close(float(got), 0.66, rel=1e-5, tol=1e-5, what='inner_best_mean')

@check('Do not select on the outer period.', id="e2", concept='ml.nested_cv')
def e2(s):
    got=s.var('outer_used_for_selection')
    expect.true(got is False, "Apply the concept to set outer_used_for_selection.")

@check('Count the tested settings.', id="e3", concept='ml.bayesian_tuning')
def e3(s):
    got=s.var('trial_count')
    expect.equal(got, 2, what='trial_count')
