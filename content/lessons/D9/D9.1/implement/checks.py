from qcheck import check, expect

@check("The interface returns the required long return evidence", concept='ml.return_prediction_limits')
def result_shape(s):
    got=s.call('signal_economics', [0.9, 0.1, 0.5, -0.2], [0.03, -0.02, 0.01, -0.01], 0.0005)
    for key in ('long_return', 'short_return', 'gross_spread', 'net_spread', 'effective_observations'): expect.true(key in got, f"Missing required result {key}")

@check("The central short_return calculation is correct for case 1", category="numerical", concept='ml.return_prediction_limits')
def numerical_case_1(s):
    got=s.call('signal_economics', [0.9, 0.1, 0.5, -0.2], [0.03, -0.02, 0.01, -0.01], 0.0005)
    expect.close(got['short_return'], -0.015, tol=1e-8, what='short_return')

@check("The central gross_spread calculation is correct for case 2", category="numerical", concept='ml.return_prediction_limits')
def numerical_case_2(s):
    got=s.call('signal_economics', [1, 2, 3], [0.0, 0.1, 0.2], 0.01)
    expect.close(got['gross_spread'], 0.2, tol=1e-8, what='gross_spread')

@check("The diagnostic reports effective observations consistently", category="quality", concept='ml.return_prediction_limits')
def diagnostic_consistency(s):
    got=s.call('signal_economics', [0.9, 0.1, 0.5, -0.2], [0.03, -0.02, 0.01, -0.01], 0.0005)
    expect.close(got['effective_observations'], 4, tol=1e-8, what='effective_observations')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.return_prediction_limits')
def documented(s):
    expect.true(s.has_docstring('signal_economics'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.return_prediction_limits')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('signal_economics'), *([], []))
