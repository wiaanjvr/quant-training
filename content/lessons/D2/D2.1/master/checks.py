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

@check("Visible master case 1", category="correctness", concept='ml.normal_equations')
def visible_1(s):
    nested_close(s.call('margin_regression_evaluation', *([1, 2, 3], [3, 5, 7], [4, 5], [9, 11], 0.1)), {'intercept': 1.0, 'slope': 2.0, 'candidate_rmse': 0.0, 'candidate_mae': 0.0, 'baseline_rmse': 5.0990195135927845, 'r_squared_test': 1.0, 'n_test': 2, 'prediction_range': [9.0, 11.0], 'decision': 'candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.normal_equations')
def invalid_input(s):
    expect.raises(ValueError, s.fn('margin_regression_evaluation'), *([1, 1], [2, 3], [2], [4], 0.1))

@check("The calculation is repeatable", category="quality", concept='ml.normal_equations')
def repeatable(s):
    first = s.call('margin_regression_evaluation', *([1, 2, 3], [3, 5, 7], [4, 5], [9, 11], 0.1))
    expect.equal(first, s.call('margin_regression_evaluation', *([1, 2, 3], [3, 5, 7], [4, 5], [9, 11], 0.1)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.normal_equations')
def documented(s):
    expect.true(s.has_docstring('margin_regression_evaluation'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.normal_equations')
def unchanged(s):
    s.expect_no_mutation('margin_regression_evaluation', *([1, 2, 3], [3, 5, 7], [4, 5], [9, 11], 0.1))

@check("Hidden check", hidden=True, category='edge', concept='ml.regression_metrics', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('margin_regression_evaluation', *([0, 1], [2, 4], [2], [8], 0.5)), {'intercept': 2.0, 'slope': 2.0, 'candidate_rmse': 2.0, 'candidate_mae': 2.0, 'baseline_rmse': 5.0, 'r_squared_test': 0.0, 'n_test': 1, 'prediction_range': [6.0, 6.0], 'decision': 'candidate'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.regression_metrics', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('margin_regression_evaluation', *([0, 1], [2, 4], [2], [8], 0.5)), {'intercept': 2.0, 'slope': 2.0, 'candidate_rmse': 2.0, 'candidate_mae': 2.0, 'baseline_rmse': 5.0, 'r_squared_test': 0.0, 'n_test': 1, 'prediction_range': [6.0, 6.0], 'decision': 'candidate'})
