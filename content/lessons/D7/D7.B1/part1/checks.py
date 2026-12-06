from qcheck import check, expect

@check("The interface returns the required mse model evidence", concept='dl.loss_functions')
def result_shape(s):
    got=s.call('sequence_forecast_report', [0.1, 0.12], [0.11, 0.13], [0.13, 0.14], [0.115, 0.125], 0.01)
    for key in ('mse_model', 'mse_ridge', 'mse_naive', 'incremental_mse', 'credible_improvement', 'decision'): expect.true(key in got, f"Missing required result {key}")

@check("The central mse_ridge calculation is correct for case 1", category="numerical", concept='dl.loss_functions')
def numerical_case_1(s):
    got=s.call('sequence_forecast_report', [0.1, 0.12], [0.11, 0.13], [0.13, 0.14], [0.115, 0.125], 0.01)
    expect.close(got['mse_ridge'], 2.5000000000000045e-05, tol=1e-8, what='mse_ridge')

@check("The central mse_naive calculation is correct for case 2", category="numerical", concept='dl.loss_functions')
def numerical_case_2(s):
    got=s.call('sequence_forecast_report', [0.1, 0.12], [0.11, 0.13], [0.13, 0.14], [0.115, 0.125], 0.01)
    expect.close(got['mse_naive'], 0.0002250000000000002, tol=1e-8, what='mse_naive')

@check("The diagnostic reports decision consistently", category="quality", concept='dl.loss_functions')
def diagnostic_consistency(s):
    got=s.call('sequence_forecast_report', [0.1, 0.12], [0.11, 0.13], [0.13, 0.14], [0.115, 0.125], 0.01)
    expect.equal(got['decision'], 'retain_baseline', what='decision')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.loss_functions')
def documented(s):
    expect.true(s.has_docstring('sequence_forecast_report'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.loss_functions')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('sequence_forecast_report'), *([], [], [], [], 0.01))

@check("Hidden check", hidden=True, category="numerical", concept='dl.loss_functions', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('sequence_forecast_report', [0.1, 0.12], [0.2, 0.2], [0.3, 0.3], [0.12, 0.14], 0.01)
    expect.close(got['mse_model'], 0.0004000000000000002, tol=1e-8, what='mse_model')

@check("Hidden check", hidden=True, category="edge", concept='dl.loss_functions', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('sequence_forecast_report'), *([], [], [1], [], 0.01))
