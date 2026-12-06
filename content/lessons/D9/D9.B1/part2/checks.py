from qcheck import check, expect

@check("The interface returns the required psi change evidence", concept='ml.return_prediction_limits')
def result_shape(s):
    got=s.call('drift_and_cost_report', 0.1, 0.3, 0.08, 0.5, 0.001)
    for key in ('psi_change', 'net_spread', 'turnover', 'action'): expect.true(key in got, f"Missing required result {key}")

@check("The central net_spread calculation is correct for case 1", category="numerical", concept='ml.return_prediction_limits')
def numerical_case_1(s):
    got=s.call('drift_and_cost_report', 0.1, 0.3, 0.08, 0.5, 0.001)
    expect.close(got['net_spread'], 0.079, tol=1e-8, what='net_spread')

@check("The central turnover calculation is correct for case 2", category="numerical", concept='ml.return_prediction_limits')
def numerical_case_2(s):
    got=s.call('drift_and_cost_report', 0.1, 0.3, 0.08, 0.5, 0.001)
    expect.close(got['turnover'], 0.5, tol=1e-8, what='turnover')

@check("The diagnostic reports action consistently", category="quality", concept='ml.return_prediction_limits')
def diagnostic_consistency(s):
    got=s.call('drift_and_cost_report', 0.1, 0.3, 0.08, 0.5, 0.001)
    expect.equal(got['action'], 'investigate', what='action')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.return_prediction_limits')
def documented(s):
    expect.true(s.has_docstring('drift_and_cost_report'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.return_prediction_limits')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('drift_and_cost_report'), *(-0.1, 0.1, 0.1, 0, 0.1))

@check("Hidden check", hidden=True, category="numerical", concept='ml.return_prediction_limits', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('drift_and_cost_report', 0.1, 0.35, 0.06, 0.8, 0.002)
    expect.close(got['psi_change'], 0.24999999999999997, tol=1e-8, what='psi_change')

@check("Hidden check", hidden=True, category="edge", concept='ml.return_prediction_limits', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('drift_and_cost_report'), *(0.1, 0.2, 0.1, -0.5, 0.1))
