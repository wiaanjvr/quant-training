from qcheck import check, expect

@check("The interface returns the required best epoch evidence", concept='dl.weight_decay_early_stopping')
def result_shape(s):
    got=s.call('regularisation_report', [0.8, 0.5, 0.2, 0.1], [0.9, 0.55, 0.5, 0.7], [0.2, -0.3, 0.1], 0.8)
    for key in ('best_epoch', 'best_validation', 'weight_norm', 'retained_fraction', 'train_validation_gap'): expect.true(key in got, f"Missing required result {key}")

@check("The central best_validation calculation is correct for case 1", category="numerical", concept='dl.weight_decay_early_stopping')
def numerical_case_1(s):
    got=s.call('regularisation_report', [0.8, 0.5, 0.2, 0.1], [0.9, 0.55, 0.5, 0.7], [0.2, -0.3, 0.1], 0.8)
    expect.close(got['best_validation'], 0.5, tol=1e-8, what='best_validation')

@check("The central weight_norm calculation is correct for case 2", category="numerical", concept='dl.weight_decay_early_stopping')
def numerical_case_2(s):
    got=s.call('regularisation_report', [1, 0.5], [0.8, 0.7], [1], 1.0)
    expect.close(got['weight_norm'], 1.0, tol=1e-8, what='weight_norm')

@check("The diagnostic reports train validation gap consistently", category="quality", concept='dl.weight_decay_early_stopping')
def diagnostic_consistency(s):
    got=s.call('regularisation_report', [0.8, 0.5, 0.2, 0.1], [0.9, 0.55, 0.5, 0.7], [0.2, -0.3, 0.1], 0.8)
    expect.close(got['train_validation_gap'], -0.3, tol=1e-8, what='train_validation_gap')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.weight_decay_early_stopping')
def documented(s):
    expect.true(s.has_docstring('regularisation_report'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.weight_decay_early_stopping')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('regularisation_report'), *([], [], []))

@check("Hidden check", hidden=True, category="numerical", concept='dl.weight_decay_early_stopping', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('regularisation_report', [0.9, 0.6, 0.4], [0.8, 0.7, 0.65], [0.4, 0.4], 0.7)
    expect.close(got['best_epoch'], 3, tol=1e-8, what='best_epoch')

@check("Hidden check", hidden=True, category="edge", concept='dl.weight_decay_early_stopping', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('regularisation_report'), *([1], [1, 2], [1]))
