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

@check("Visible apply case 1", category="correctness", concept='ml.ridge')
def visible_1(s):
    nested_close(s.call('ridge_regularisation_path', *([1.0, 1.0], [1.0, 3.0], [0.0, 2.0])), [{'penalty': 0.0, 'coefficient': 2.0, 'train_mse': 1.0}, {'penalty': 2.0, 'coefficient': 1.0, 'train_mse': 2.0}])

@check("Invalid domain input is rejected", category="edge", concept='ml.ridge')
def invalid_input(s):
    expect.raises(ValueError, s.fn('ridge_regularisation_path'), *([1.0], [2.0], []))

@check("The calculation is repeatable", category="quality", concept='ml.ridge')
def repeatable(s):
    first = s.call('ridge_regularisation_path', *([1.0, 1.0], [1.0, 3.0], [0.0, 2.0]))
    expect.equal(first, s.call('ridge_regularisation_path', *([1.0, 1.0], [1.0, 3.0], [0.0, 2.0])), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.ridge')
def documented(s):
    expect.true(s.has_docstring('ridge_regularisation_path'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.ridge')
def unchanged(s):
    s.expect_no_mutation('ridge_regularisation_path', *([1.0, 1.0], [1.0, 3.0], [0.0, 2.0]))

@check("Hidden check", hidden=True, category='edge', concept='ml.ridge_bayes', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('ridge_regularisation_path', *([1.0], [4.0], [1.0])), [{'penalty': 1.0, 'coefficient': 2.0, 'train_mse': 4.0}])
