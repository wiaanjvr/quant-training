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

@check("Visible apply case 1", category="correctness", concept='ml.bias_variance')
def visible_1(s):
    nested_close(s.call('choose_complexity_from_curves', *([{'name': 'linear', 'complexity': 1, 'train_loss': 0.18, 'validation_losses': [0.2, 0.21]}, {'name': 'quadratic', 'complexity': 2, 'train_loss': 0.12, 'validation_losses': [0.18, 0.17]}], 0.01)), {'chosen': 'quadratic', 'mean_loss': 0.175, 'train_loss': 0.12, 'validation_sd': 0.007071067811865475, 'comparison_count': 2})

@check("Visible apply case 2", category="correctness", concept='ml.bias_variance')
def visible_2(s):
    nested_close(s.call('choose_complexity_from_curves', *([{'name': 'shallow', 'complexity': 2, 'train_loss': 0.1, 'validation_losses': [0.16, 0.16]}, {'name': 'deep', 'complexity': 8, 'train_loss': 0.01, 'validation_losses': [0.157, 0.16]}], 0.01)), {'chosen': 'shallow', 'mean_loss': 0.16, 'train_loss': 0.1, 'validation_sd': 0.0, 'comparison_count': 2})

@check("Invalid domain input is rejected", category="edge", concept='ml.bias_variance')
def invalid_input(s):
    expect.raises(ValueError, s.fn('choose_complexity_from_curves'), *([], 0.01))

@check("The calculation is repeatable", category="quality", concept='ml.bias_variance')
def repeatable(s):
    first = s.call('choose_complexity_from_curves', *([{'name': 'linear', 'complexity': 1, 'train_loss': 0.18, 'validation_losses': [0.2, 0.21]}, {'name': 'quadratic', 'complexity': 2, 'train_loss': 0.12, 'validation_losses': [0.18, 0.17]}], 0.01))
    expect.equal(first, s.call('choose_complexity_from_curves', *([{'name': 'linear', 'complexity': 1, 'train_loss': 0.18, 'validation_losses': [0.2, 0.21]}, {'name': 'quadratic', 'complexity': 2, 'train_loss': 0.12, 'validation_losses': [0.18, 0.17]}], 0.01)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.bias_variance')
def documented(s):
    expect.true(s.has_docstring('choose_complexity_from_curves'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.bias_variance')
def unchanged(s):
    s.expect_no_mutation('choose_complexity_from_curves', *([{'name': 'linear', 'complexity': 1, 'train_loss': 0.18, 'validation_losses': [0.2, 0.21]}, {'name': 'quadratic', 'complexity': 2, 'train_loss': 0.12, 'validation_losses': [0.18, 0.17]}], 0.01))

@check("Hidden check", hidden=True, category='edge', concept='ml.learning_curves', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('choose_complexity_from_curves', *([{'name': 'ridge', 'complexity': 1, 'train_loss': 0.2, 'validation_losses': [0.19, 0.21]}], 0.0)), {'chosen': 'ridge', 'mean_loss': 0.2, 'train_loss': 0.2, 'validation_sd': 0.01414213562373095, 'comparison_count': 1})
