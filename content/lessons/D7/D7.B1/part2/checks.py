from qcheck import check, expect

@check("The interface returns the required features evidence", concept='dl.loss_functions')
def result_shape(s):
    got=s.call('volatility_sequence_windows', [0.1, 0.2, 0.3, 0.4, 0.5], 2, 1)
    for key in ('features', 'targets', 'rows', 'last_target_index', 'chronological'): expect.true(key in got, f"Missing required result {key}")

@check("The central targets calculation is correct for case 1", category="numerical", concept='dl.loss_functions')
def numerical_case_1(s):
    got=s.call('volatility_sequence_windows', [0.1, 0.2, 0.3, 0.4, 0.5], 2, 1)
    expect.equal(got['targets'], [0.3, 0.4, 0.5], what='targets')

@check("The central rows calculation is correct for case 2", category="numerical", concept='dl.loss_functions')
def numerical_case_2(s):
    got=s.call('volatility_sequence_windows', [0.1, 0.2, 0.3, 0.4, 0.5], 2, 1)
    expect.close(got['rows'], 3, tol=1e-8, what='rows')

@check("The diagnostic reports chronological consistently", category="quality", concept='dl.loss_functions')
def diagnostic_consistency(s):
    got=s.call('volatility_sequence_windows', [0.1, 0.2, 0.3, 0.4, 0.5], 2, 1)
    expect.equal(got['chronological'], True, what='chronological')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.loss_functions')
def documented(s):
    expect.true(s.has_docstring('volatility_sequence_windows'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.loss_functions')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('volatility_sequence_windows'), *([1, 2], 0, 1))

@check("Hidden check", hidden=True, category="numerical", concept='dl.loss_functions', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('volatility_sequence_windows', [0.1, 0.2, 0.3, 0.4, 0.5, 0.6], 3, 2)
    expect.equal(got['features'], [[0.1, 0.2, 0.3], [0.2, 0.3, 0.4]], what='features')

@check("Hidden check", hidden=True, category="edge", concept='dl.loss_functions', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('volatility_sequence_windows'), *([1, 2], 3, 0))
