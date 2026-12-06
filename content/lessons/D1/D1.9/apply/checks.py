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

@check("Visible apply case 1", category="correctness", concept='ml.partial_dependence')
def visible_1(s):
    nested_close(s.call('partial_dependence_curve', *([{'feature_value': 1.0, 'predictions': [0.2, 0.4], 'in_support': True}, {'feature_value': 2.0, 'predictions': [0.3, 0.7], 'in_support': False}],)), [{'feature_value': 1.0, 'pdp': 0.3, 'ice_sd': 0.1, 'in_support': True}, {'feature_value': 2.0, 'pdp': 0.5, 'ice_sd': 0.2, 'in_support': False}])

@check("Invalid domain input is rejected", category="edge", concept='ml.partial_dependence')
def invalid_input(s):
    expect.raises(ValueError, s.fn('partial_dependence_curve'), *([],))

@check("The calculation is repeatable", category="quality", concept='ml.partial_dependence')
def repeatable(s):
    first = s.call('partial_dependence_curve', *([{'feature_value': 1.0, 'predictions': [0.2, 0.4], 'in_support': True}, {'feature_value': 2.0, 'predictions': [0.3, 0.7], 'in_support': False}],))
    expect.equal(first, s.call('partial_dependence_curve', *([{'feature_value': 1.0, 'predictions': [0.2, 0.4], 'in_support': True}, {'feature_value': 2.0, 'predictions': [0.3, 0.7], 'in_support': False}],)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.partial_dependence')
def documented(s):
    expect.true(s.has_docstring('partial_dependence_curve'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.partial_dependence')
def unchanged(s):
    s.expect_no_mutation('partial_dependence_curve', *([{'feature_value': 1.0, 'predictions': [0.2, 0.4], 'in_support': True}, {'feature_value': 2.0, 'predictions': [0.3, 0.7], 'in_support': False}],))

@check("Hidden check", hidden=True, category='edge', concept='ml.interpretability_limits', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('partial_dependence_curve', *([{'feature_value': 4.0, 'predictions': [0.8, 0.8], 'in_support': True}],)), [{'feature_value': 4.0, 'pdp': 0.8, 'ice_sd': 0.0, 'in_support': True}])
