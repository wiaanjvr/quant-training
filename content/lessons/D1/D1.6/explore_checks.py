from qcheck import check, expect

@check('Calculate debt/equity.', id="e1", concept='ml.feature_scaling')
def e1(s):
    got=s.var('debt_equity')
    expect.close(float(got), 1.5, rel=1e-5, tol=1e-5, what='debt_equity')

@check('Calculate sales divided by market capitalisation.', id="e2", concept='ml.feature_construction')
def e2(s):
    got=s.var('sales_to_market_cap')
    expect.close(float(got), 2.0, rel=1e-5, tol=1e-5, what='sales_to_market_cap')

@check('Scaling statistics must be fitted only on training rows.', id="e3", concept='ml.stable_features')
def e3(s):
    got=s.var('train_only_scaling')
    expect.true(got is True, "Apply the concept to set train_only_scaling.")
