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

@check("Visible apply case 1", category="correctness", concept='ml.gradient_boosting')
def visible_1(s):
    nested_close(s.call('one_dimensional_boosting_rounds', *([0.0, 1.0], [0, 1], 0.1, 2)), [{'round': 1, 'predictions': [0.45, 0.55], 'mse': 0.2025}, {'round': 2, 'predictions': [0.405, 0.595], 'mse': 0.164025}])

@check("Invalid domain input is rejected", category="edge", concept='ml.gradient_boosting')
def invalid_input(s):
    expect.raises(ValueError, s.fn('one_dimensional_boosting_rounds'), *([], [], 0.1, 2))

@check("The calculation is repeatable", category="quality", concept='ml.gradient_boosting')
def repeatable(s):
    first = s.call('one_dimensional_boosting_rounds', *([0.0, 1.0], [0, 1], 0.1, 2))
    expect.equal(first, s.call('one_dimensional_boosting_rounds', *([0.0, 1.0], [0, 1], 0.1, 2)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.gradient_boosting')
def documented(s):
    expect.true(s.has_docstring('one_dimensional_boosting_rounds'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.gradient_boosting')
def unchanged(s):
    s.expect_no_mutation('one_dimensional_boosting_rounds', *([0.0, 1.0], [0, 1], 0.1, 2))

@check("Hidden check", hidden=True, category='edge', concept='ml.shrinkage_early_stopping', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('one_dimensional_boosting_rounds', *([1.0, 1.0], [0, 1], 0.5, 1)), [{'round': 1, 'predictions': [1.0, 1.0], 'mse': 0.0}])
