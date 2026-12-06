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

@check("Visible apply case 1", category="correctness", concept='ml.knn')
def visible_1(s):
    nested_close(s.call('standardised_knn_prediction', *([0.0, 10.0], [([0.0, 9.0], 'quality'), ([1.0, 10.0], 'quality'), ([20.0, 30.0], 'weak')], 1)), {'means': [7.0, 16.333333333333332], 'stds': [9.201449161228174, 9.672412085697939], 'nearest': ['quality'], 'prediction': 'quality'})

@check("Invalid domain input is rejected", category="edge", concept='ml.knn')
def invalid_input(s):
    expect.raises(ValueError, s.fn('standardised_knn_prediction'), *([1.0, 2.0], [([1.0, 2.0], 'a'), ([1.0, 3.0], 'b')], 1))

@check("The calculation is repeatable", category="quality", concept='ml.knn')
def repeatable(s):
    first = s.call('standardised_knn_prediction', *([0.0, 10.0], [([0.0, 9.0], 'quality'), ([1.0, 10.0], 'quality'), ([20.0, 30.0], 'weak')], 1))
    expect.equal(first, s.call('standardised_knn_prediction', *([0.0, 10.0], [([0.0, 9.0], 'quality'), ([1.0, 10.0], 'quality'), ([20.0, 30.0], 'weak')], 1)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.knn')
def documented(s):
    expect.true(s.has_docstring('standardised_knn_prediction'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.knn')
def unchanged(s):
    s.expect_no_mutation('standardised_knn_prediction', *([0.0, 10.0], [([0.0, 9.0], 'quality'), ([1.0, 10.0], 'quality'), ([20.0, 30.0], 'weak')], 1))

@check("Hidden check", hidden=True, category='edge', concept='ml.feature_scaling', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('standardised_knn_prediction', *([1.0], [([0.0], 'a'), ([2.0], 'b')], 2)), {'means': [1.0], 'stds': [1.0], 'nearest': ['a', 'b'], 'prediction': 'a'})
