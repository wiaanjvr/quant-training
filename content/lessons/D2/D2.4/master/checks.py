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

@check("Visible master case 1", category="correctness", concept='ml.ridge')
def visible_1(s):
    nested_close(s.call('select_ridge_penalty', *([1.0, 1.0], [1.0, 3.0], [{'penalty': 0.1, 'validation_losses': [0.3, 0.34]}, {'penalty': 1.0, 'validation_losses': [0.25, 0.27]}, {'penalty': 10.0, 'validation_losses': [0.8, 0.9]}], 0.3, 0.02)), {'penalty': 1.0, 'coefficient': 1.3333333333333333, 'mean_validation_loss': 0.26, 'path': [{'penalty': 0.1, 'mean': 0.32, 'folds': [0.3, 0.34]}, {'penalty': 1.0, 'mean': 0.26, 'folds': [0.25, 0.27]}, {'penalty': 10.0, 'mean': 0.85, 'folds': [0.8, 0.9]}], 'baseline_validation_loss': 0.3})

@check("Invalid domain input is rejected", category="edge", concept='ml.ridge')
def invalid_input(s):
    expect.raises(ValueError, s.fn('select_ridge_penalty'), *([], [], [], 0.3, 0.01))

@check("The calculation is repeatable", category="quality", concept='ml.ridge')
def repeatable(s):
    first = s.call('select_ridge_penalty', *([1.0, 1.0], [1.0, 3.0], [{'penalty': 0.1, 'validation_losses': [0.3, 0.34]}, {'penalty': 1.0, 'validation_losses': [0.25, 0.27]}, {'penalty': 10.0, 'validation_losses': [0.8, 0.9]}], 0.3, 0.02))
    expect.equal(first, s.call('select_ridge_penalty', *([1.0, 1.0], [1.0, 3.0], [{'penalty': 0.1, 'validation_losses': [0.3, 0.34]}, {'penalty': 1.0, 'validation_losses': [0.25, 0.27]}, {'penalty': 10.0, 'validation_losses': [0.8, 0.9]}], 0.3, 0.02)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.ridge')
def documented(s):
    expect.true(s.has_docstring('select_ridge_penalty'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.ridge')
def unchanged(s):
    s.expect_no_mutation('select_ridge_penalty', *([1.0, 1.0], [1.0, 3.0], [{'penalty': 0.1, 'validation_losses': [0.3, 0.34]}, {'penalty': 1.0, 'validation_losses': [0.25, 0.27]}, {'penalty': 10.0, 'validation_losses': [0.8, 0.9]}], 0.3, 0.02))

@check("Hidden check", hidden=True, category='edge', concept='ml.ridge_bayes', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('select_ridge_penalty', *([1.0], [4.0], [{'penalty': 2.0, 'validation_losses': [0.4]}], 0.5, 0.0)), {'penalty': 2.0, 'coefficient': 1.3333333333333333, 'mean_validation_loss': 0.4, 'path': [{'penalty': 2.0, 'mean': 0.4, 'folds': [0.4]}], 'baseline_validation_loss': 0.5})

@check("Hidden check", hidden=True, category="numerical", concept='ml.ridge_bayes', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('select_ridge_penalty', *([1.0], [4.0], [{'penalty': 2.0, 'validation_losses': [0.4]}], 0.5, 0.0)), {'penalty': 2.0, 'coefficient': 1.3333333333333333, 'mean_validation_loss': 0.4, 'path': [{'penalty': 2.0, 'mean': 0.4, 'folds': [0.4]}], 'baseline_validation_loss': 0.5})
