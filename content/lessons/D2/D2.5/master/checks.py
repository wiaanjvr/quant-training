import math
from qcheck import check, expect

def nested_close(actual, expected, path="result"):
    if isinstance(expected, dict):
        expect.is_type(actual, dict, what=path)
        expect.equal(set(actual), set(expected), what=f"{path} keys")
        for key in expected:
            nested_close(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, (list, tuple)):
        expect.true(isinstance(actual, (list, tuple)) and len(actual) == len(expected), f"{path} length does not match")
        for index, (got, wanted) in enumerate(zip(actual, expected)):
            nested_close(got, wanted, f"{path}[{index}]")
    elif isinstance(expected, float):
        expect.true(isinstance(actual, (int, float)) and math.isclose(actual, expected, rel_tol=1e-8, abs_tol=1e-8), f"{path}: {actual!r} != {expected!r}")
    else:
        expect.equal(actual, expected, what=path)

@check("Visible master case 1", category="correctness", concept='ml.lasso')
def visible_1(s):
    nested_close(s.call('evaluate_sparse_selection_stability', *([{'coefficients': {'roe': 1.0, 'debt': 0.2, 'cash': 0.0}, 'validation_loss': 0.18}, {'coefficients': {'roe': 0.8, 'debt': 0.0, 'cash': 0.0}, 'validation_loss': 0.19}], 0.25, 0.75, 1, 0.03)), {'coefficient_frequency': {'debt': 0.5, 'roe': 1.0}, 'stable_features': ['roe'], 'mean_validation_loss': 0.185, 'distinct_selected_sets': 2, 'folds': 2, 'decision': 'baseline'})

@check("Invalid domain input is rejected", category="edge", concept='ml.lasso')
def invalid_input(s):
    expect.raises(ValueError, s.fn('evaluate_sparse_selection_stability'), *([], 0.2, 0.5, 1, 0.01))

@check("The calculation is repeatable", category="quality", concept='ml.lasso')
def repeatable(s):
    first = s.call('evaluate_sparse_selection_stability', *([{'coefficients': {'roe': 1.0, 'debt': 0.2, 'cash': 0.0}, 'validation_loss': 0.18}, {'coefficients': {'roe': 0.8, 'debt': 0.0, 'cash': 0.0}, 'validation_loss': 0.19}], 0.25, 0.75, 1, 0.03))
    expect.equal(first, s.call('evaluate_sparse_selection_stability', *([{'coefficients': {'roe': 1.0, 'debt': 0.2, 'cash': 0.0}, 'validation_loss': 0.18}, {'coefficients': {'roe': 0.8, 'debt': 0.0, 'cash': 0.0}, 'validation_loss': 0.19}], 0.25, 0.75, 1, 0.03)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.lasso')
def documented(s):
    expect.true(s.has_docstring('evaluate_sparse_selection_stability'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.lasso')
def unchanged(s):
    s.expect_no_mutation('evaluate_sparse_selection_stability', *([{'coefficients': {'roe': 1.0, 'debt': 0.2, 'cash': 0.0}, 'validation_loss': 0.18}, {'coefficients': {'roe': 0.8, 'debt': 0.0, 'cash': 0.0}, 'validation_loss': 0.19}], 0.25, 0.75, 1, 0.03))

@check("Hidden check", hidden=True, category='edge', concept='ml.selection_stability', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('evaluate_sparse_selection_stability', *([{'coefficients': {'roe': 1.0, 'cash': 0.0}, 'validation_loss': 0.17}, {'coefficients': {'roe': 0.8, 'cash': 0.0}, 'validation_loss': 0.18}], 0.25, 1.0, 1, 0.05)), {'coefficient_frequency': {'roe': 1.0}, 'stable_features': ['roe'], 'mean_validation_loss': 0.175, 'distinct_selected_sets': 1, 'folds': 2, 'decision': 'review_candidate'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.selection_stability', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('evaluate_sparse_selection_stability', *([{'coefficients': {'roe': 1.0, 'cash': 0.0}, 'validation_loss': 0.17}, {'coefficients': {'roe': 0.8, 'cash': 0.0}, 'validation_loss': 0.18}], 0.25, 1.0, 1, 0.05)), {'coefficient_frequency': {'roe': 1.0}, 'stable_features': ['roe'], 'mean_validation_loss': 0.175, 'distinct_selected_sets': 1, 'folds': 2, 'decision': 'review_candidate'})
