from qcheck import check, expect

@check("The interface returns the required decision evidence", concept='ml.return_prediction_limits')
def result_shape(s):
    got=s.call('investment_model_decision', 0.05, 0.02, 0.3, 0.8, True)
    for key in ('decision', 'retrain', 'retire', 'caveat'): expect.true(key in got, f"Missing required result {key}")

@check("The central retrain calculation is correct for case 1", category="numerical", concept='ml.return_prediction_limits')
def numerical_case_1(s):
    got=s.call('investment_model_decision', 0.05, 0.02, 0.3, 0.8, True)
    expect.equal(got['retrain'], True, what='retrain')

@check("The central retire calculation is correct for case 2", category="numerical", concept='ml.return_prediction_limits')
def numerical_case_2(s):
    got=s.call('investment_model_decision', 0.05, 0.02, 0.3, 0.8, True)
    expect.equal(got['retire'], False, what='retire')

@check("The diagnostic reports caveat consistently", category="quality", concept='ml.return_prediction_limits')
def diagnostic_consistency(s):
    got=s.call('investment_model_decision', 0.05, 0.02, 0.3, 0.8, True)
    expect.equal(got['caveat'], 'Historical performance is not proof of future results; monitor costs, drift and explanation stability before any client use.', what='caveat')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.return_prediction_limits')
def documented(s):
    expect.true(s.has_docstring('investment_model_decision'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.return_prediction_limits')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('investment_model_decision'), *(0.1, 0.1, -0.1, 0.8, True))

@check("Hidden check", hidden=True, category="numerical", concept='ml.return_prediction_limits', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('investment_model_decision', 0.2, -0.01, 0.3, 0.9, False)
    expect.equal(got['decision'], 'retire', what='decision')

@check("Hidden check", hidden=True, category="edge", concept='ml.return_prediction_limits', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('investment_model_decision'), *(0.1, 0.1, 0.5, 1.2, True))
