from qcheck import check, expect

@check("The interface returns the required true positive evidence", concept='ml.default_models')
def result_shape(s):
    got=s.call('credit_threshold', [0.1, 0.4, 0.7, 0.9], [0, 0, 1, 1], 2, 10, 0.5)
    for key in ('true_positive', 'false_positive', 'false_negative', 'true_negative', 'cost', 'precision'): expect.true(key in got, f"Missing required result {key}")

@check("The central false_positive calculation is correct for case 1", category="numerical", concept='ml.default_models')
def numerical_case_1(s):
    got=s.call('credit_threshold', [0.1, 0.4, 0.7, 0.9], [0, 0, 1, 1], 2, 10, 0.5)
    expect.close(got['false_positive'], 0, tol=1e-8, what='false_positive')

@check("The central false_negative calculation is correct for case 2", category="numerical", concept='ml.default_models')
def numerical_case_2(s):
    got=s.call('credit_threshold', [0.2, 0.8], [1, 0], 1, 4, 0.5)
    expect.close(got['false_negative'], 1, tol=1e-8, what='false_negative')

@check("The diagnostic reports precision consistently", category="quality", concept='ml.default_models')
def diagnostic_consistency(s):
    got=s.call('credit_threshold', [0.1, 0.4, 0.7, 0.9], [0, 0, 1, 1], 2, 10, 0.5)
    expect.close(got['precision'], 1.0, tol=1e-8, what='precision')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.default_models')
def documented(s):
    expect.true(s.has_docstring('credit_threshold'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.default_models')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('credit_threshold'), *([], []))

@check("Hidden check", hidden=True, category="numerical", concept='ml.default_models', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('credit_threshold', [0.15, 0.45, 0.55], [0, 1, 0], 3, 8, 0.4)
    expect.close(got['true_positive'], 1, tol=1e-8, what='true_positive')

@check("Hidden check", hidden=True, category="edge", concept='ml.default_models', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('credit_threshold'), *([1.2], [1]))
