from qcheck import check, expect

@check("The interface returns the required weights evidence", concept='ml.ml_covariance')
def result_shape(s):
    got=s.call('risk_controlled_weights', [0.04, 0.02], [0.02, 0.01], 0.5, 2)
    for key in ('weights', 'maximum_weight', 'forecast_weight', 'neutral_weight'): expect.true(key in got, f"Missing required result {key}")

@check("The central maximum_weight calculation is correct for case 1", category="numerical", concept='ml.ml_covariance')
def numerical_case_1(s):
    got=s.call('risk_controlled_weights', [0.04, 0.02], [0.02, 0.01], 0.5, 2)
    expect.close(got['maximum_weight'], 0.6616666666666666, tol=1e-8, what='maximum_weight')

@check("The central forecast_weight calculation is correct for case 2", category="numerical", concept='ml.ml_covariance')
def numerical_case_2(s):
    got=s.call('risk_controlled_weights', [0.1, -0.1], [0.04, 0.04], 0, 2)
    expect.close(got['forecast_weight'], 0.0, tol=1e-8, what='forecast_weight')

@check("The diagnostic reports neutral weight consistently", category="quality", concept='ml.ml_covariance')
def diagnostic_consistency(s):
    got=s.call('risk_controlled_weights', [0.04, 0.02], [0.02, 0.01], 0.5, 2)
    expect.close(got['neutral_weight'], 0.5, tol=1e-8, what='neutral_weight')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.ml_covariance')
def documented(s):
    expect.true(s.has_docstring('risk_controlled_weights'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.ml_covariance')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('risk_controlled_weights'), *([1], [1]))

@check("Hidden check", hidden=True, category="numerical", concept='ml.ml_covariance', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('risk_controlled_weights', [0.08, 0.01], [0.01, 0.04], 0.8, 3)
    expect.equal(got['weights'], [0.8186666666666667, 0.18133333333333335], what='weights')

@check("Hidden check", hidden=True, category="edge", concept='ml.ml_covariance', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('risk_controlled_weights'), *([1, 2], [0, 1]))
