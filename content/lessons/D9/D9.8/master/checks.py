from qcheck import check, expect

@check("The interface returns the required importance evidence", concept='ml.shap')
def result_shape(s):
    got=s.call('permutation_importance', 0.2, [0.25, 0.4, 0.18])
    for key in ('importance', 'ranking', 'mean_importance', 'largest'): expect.true(key in got, f"Missing required result {key}")

@check("The central ranking calculation is correct for case 1", category="numerical", concept='ml.shap')
def numerical_case_1(s):
    got=s.call('permutation_importance', 0.2, [0.25, 0.4, 0.18])
    expect.equal(got['ranking'], [1, 0, 2], what='ranking')

@check("The central mean_importance calculation is correct for case 2", category="numerical", concept='ml.shap')
def numerical_case_2(s):
    got=s.call('permutation_importance', 0.1, [0.11, 0.12])
    expect.close(got['mean_importance'], 0.014999999999999993, tol=1e-8, what='mean_importance')

@check("The diagnostic reports largest consistently", category="quality", concept='ml.shap')
def diagnostic_consistency(s):
    got=s.call('permutation_importance', 0.2, [0.25, 0.4, 0.18])
    expect.close(got['largest'], 0.2, tol=1e-8, what='largest')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.shap')
def documented(s):
    expect.true(s.has_docstring('permutation_importance'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.shap')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('permutation_importance'), *(-0.1, [0.2]))

@check("Hidden check", hidden=True, category="numerical", concept='ml.shap', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('permutation_importance', 0.15, [0.3, 0.17, 0.16])
    expect.equal(got['importance'], [0.15, 0.020000000000000018, 0.010000000000000009], what='importance')

@check("Hidden check", hidden=True, category="edge", concept='ml.shap', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('permutation_importance'), *(0.2, []))
