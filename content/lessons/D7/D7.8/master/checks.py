from qcheck import check, expect

@check("The interface returns the required states evidence", concept='dl.rnn')
def result_shape(s):
    got=s.call('rnn_sequence', [0.1, -0.2, 0.3], 0.8, 1, 0.0)
    for key in ('states', 'final', 'maximum', 'steps'): expect.true(key in got, f"Missing required result {key}")

@check("The central final calculation is correct for case 1", category="numerical", concept='dl.rnn')
def numerical_case_1(s):
    got=s.call('rnn_sequence', [0.1, -0.2, 0.3], 0.8, 1, 0.0)
    expect.close(got['final'], 0.20145507217497344, tol=1e-8, what='final')

@check("The central maximum calculation is correct for case 2", category="numerical", concept='dl.rnn')
def numerical_case_2(s):
    got=s.call('rnn_sequence', [2, -1], 0.5, 0.2, 0.1)
    expect.close(got['maximum'], 0.46211715726000974, tol=1e-8, what='maximum')

@check("The diagnostic reports steps consistently", category="quality", concept='dl.rnn')
def diagnostic_consistency(s):
    got=s.call('rnn_sequence', [0.1, -0.2, 0.3], 0.8, 1, 0.0)
    expect.close(got['steps'], 3, tol=1e-8, what='steps')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.rnn')
def documented(s):
    expect.true(s.has_docstring('rnn_sequence'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.rnn')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('rnn_sequence'), *([], 1, 1, 0))

@check("Hidden check", hidden=True, category="numerical", concept='dl.rnn', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('rnn_sequence', [0.2, 0.1, -0.4], 0.3, 0.7, -0.05)
    expect.equal(got['states'], [0.08975778474716009, 0.04689291834214522, -0.30582410947199024], what='states')

@check("Hidden check", hidden=True, category="edge", concept='dl.rnn', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('rnn_sequence'), *([1], 'bad', 1, 0))
