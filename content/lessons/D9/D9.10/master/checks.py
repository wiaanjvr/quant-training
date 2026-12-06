from qcheck import check, expect

@check("The interface returns the required psi evidence", concept='ml.data_drift')
def result_shape(s):
    got=s.call('monitoring_plan_score', [0.5, 0.5], [0.7, 0.3], 0.7, 0.75, 0.1)
    for key in ('psi', 'metric_decay', 'action', 'requires_labels'): expect.true(key in got, f"Missing required result {key}")

@check("The central metric_decay calculation is correct for case 1", category="numerical", concept='ml.data_drift')
def numerical_case_1(s):
    got=s.call('monitoring_plan_score', [0.5, 0.5], [0.7, 0.3], 0.7, 0.75, 0.1)
    expect.close(got['metric_decay'], 0.050000000000000044, tol=1e-8, what='metric_decay')

@check("The central action calculation is correct for case 2", category="numerical", concept='ml.data_drift')
def numerical_case_2(s):
    got=s.call('monitoring_plan_score', [0.5, 0.5], [0.5, 0.5], 0.6, 0.8, 0.1)
    expect.equal(got['action'], 'stop', what='action')

@check("The diagnostic reports requires labels consistently", category="quality", concept='ml.data_drift')
def diagnostic_consistency(s):
    got=s.call('monitoring_plan_score', [0.5, 0.5], [0.7, 0.3], 0.7, 0.75, 0.1)
    expect.equal(got['requires_labels'], False, what='requires_labels')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.data_drift')
def documented(s):
    expect.true(s.has_docstring('monitoring_plan_score'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.data_drift')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('monitoring_plan_score'), *([0.4, 0.4], [0.5, 0.5], 1, 1))

@check("Hidden check", hidden=True, category="numerical", concept='ml.data_drift', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('monitoring_plan_score', [0.4, 0.6], [0.2, 0.8], 0.65, 0.8, 0.05)
    expect.close(got['psi'], 0.19616585060234526, tol=1e-8, what='psi')

@check("Hidden check", hidden=True, category="edge", concept='ml.data_drift', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('monitoring_plan_score'), *([0.5, 0.5], [0.7, 0.2], 0.8, 0.9, 0.1))
