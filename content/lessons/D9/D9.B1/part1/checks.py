from qcheck import check, expect

@check("The interface returns the required gaps evidence", concept='ml.return_prediction_limits')
def result_shape(s):
    got=s.call('live_signal_diagnosis', [0.1, 0.08, 0.07], [0.07, 0.04, 0.06], 0.8, 20)
    for key in ('gaps', 'mean_decay', 'coverage_share', 'trial_adjusted', 'diagnosis'): expect.true(key in got, f"Missing required result {key}")

@check("The central mean_decay calculation is correct for case 1", category="numerical", concept='ml.return_prediction_limits')
def numerical_case_1(s):
    got=s.call('live_signal_diagnosis', [0.1, 0.08, 0.07], [0.07, 0.04, 0.06], 0.8, 20)
    expect.close(got['mean_decay'], 0.026666666666666672, tol=1e-8, what='mean_decay')

@check("The central coverage_share calculation is correct for case 2", category="numerical", concept='ml.return_prediction_limits')
def numerical_case_2(s):
    got=s.call('live_signal_diagnosis', [0.1, 0.08, 0.07], [0.07, 0.04, 0.06], 0.8, 20)
    expect.close(got['coverage_share'], 0.8, tol=1e-8, what='coverage_share')

@check("The diagnostic reports diagnosis consistently", category="quality", concept='ml.return_prediction_limits')
def diagnostic_consistency(s):
    got=s.call('live_signal_diagnosis', [0.1, 0.08, 0.07], [0.07, 0.04, 0.06], 0.8, 20)
    expect.equal(got['diagnosis'], 'drift', what='diagnosis')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.return_prediction_limits')
def documented(s):
    expect.true(s.has_docstring('live_signal_diagnosis'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.return_prediction_limits')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('live_signal_diagnosis'), *([], [], 0.5, 1))

@check("Hidden check", hidden=True, category="numerical", concept='ml.return_prediction_limits', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('live_signal_diagnosis', [0.12, 0.1, 0.03], [0.09, 0.11, 0.02], 0.6, 50)
    expect.equal(got['gaps'], [0.03, -0.009999999999999995, 0.009999999999999998], what='gaps')

@check("Hidden check", hidden=True, category="edge", concept='ml.return_prediction_limits', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('live_signal_diagnosis'), *([0.1], [], 0.5, 1))
