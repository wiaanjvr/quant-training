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

@check("Visible master case 1", category="correctness", concept='ml.basis_expansion')
def visible_1(s):
    nested_close(s.call('select_polynomial_complexity', *([-1, 0, 1, 2], [2, 1, 2, 5], [{'degree': 1, 'validation_losses': [0.4, 0.45]}, {'degree': 2, 'validation_losses': [0.2, 0.21]}, {'degree': 3, 'validation_losses': [0.19, 0.2]}], 0.02, [2, 3])), {'degree': 2, 'coefficients': [1.25, 1.5, 2.25], 'mean_validation_loss': 0.205, 'comparison_count': 3, 'support': [-1.0, 2.0], 'predictions': [{'x': 2.0, 'prediction': 5.0, 'extrapolating': False}, {'x': 3.0, 'prediction': 10.0, 'extrapolating': True}]})

@check("Invalid domain input is rejected", category="edge", concept='ml.basis_expansion')
def invalid_input(s):
    expect.raises(ValueError, s.fn('select_polynomial_complexity'), *([1], [2], [], 0.01, []))

@check("The calculation is repeatable", category="quality", concept='ml.basis_expansion')
def repeatable(s):
    first = s.call('select_polynomial_complexity', *([-1, 0, 1, 2], [2, 1, 2, 5], [{'degree': 1, 'validation_losses': [0.4, 0.45]}, {'degree': 2, 'validation_losses': [0.2, 0.21]}, {'degree': 3, 'validation_losses': [0.19, 0.2]}], 0.02, [2, 3]))
    expect.equal(first, s.call('select_polynomial_complexity', *([-1, 0, 1, 2], [2, 1, 2, 5], [{'degree': 1, 'validation_losses': [0.4, 0.45]}, {'degree': 2, 'validation_losses': [0.2, 0.21]}, {'degree': 3, 'validation_losses': [0.19, 0.2]}], 0.02, [2, 3])), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.basis_expansion')
def documented(s):
    expect.true(s.has_docstring('select_polynomial_complexity'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.basis_expansion')
def unchanged(s):
    s.expect_no_mutation('select_polynomial_complexity', *([-1, 0, 1, 2], [2, 1, 2, 5], [{'degree': 1, 'validation_losses': [0.4, 0.45]}, {'degree': 2, 'validation_losses': [0.2, 0.21]}, {'degree': 3, 'validation_losses': [0.19, 0.2]}], 0.02, [2, 3]))

@check("Hidden check", hidden=True, category='edge', concept='ml.complexity_control', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('select_polynomial_complexity', *([-1, 0, 1], [2, 1, 2], [{'degree': 0, 'validation_losses': [0.5]}, {'degree': 2, 'validation_losses': [0.1]}], 0.0, [-2])), {'degree': 2, 'coefficients': [1.0, 0.0, 1.0], 'mean_validation_loss': 0.1, 'comparison_count': 2, 'support': [-1.0, 1.0], 'predictions': [{'x': -2.0, 'prediction': 5.0, 'extrapolating': True}]})

@check("Hidden check", hidden=True, category="numerical", concept='ml.complexity_control', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('select_polynomial_complexity', *([-1, 0, 1], [2, 1, 2], [{'degree': 0, 'validation_losses': [0.5]}, {'degree': 2, 'validation_losses': [0.1]}], 0.0, [-2])), {'degree': 2, 'coefficients': [1.0, 0.0, 1.0], 'mean_validation_loss': 0.1, 'comparison_count': 2, 'support': [-1.0, 1.0], 'predictions': [{'x': -2.0, 'prediction': 5.0, 'extrapolating': True}]})
