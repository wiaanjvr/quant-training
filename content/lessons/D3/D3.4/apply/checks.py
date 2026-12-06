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

@check("Visible apply case 1", category="correctness", concept='ml.random_forest')
def visible_1(s):
    nested_close(s.call('out_of_bag_average', *([(0.2, {0, 1}), (0.8, set()), (0.6, {1, 2})], 0)), {'oob_prediction': 0.7, 'trees_used': 2, 'trees_in_sample': 1})

@check("Invalid domain input is rejected", category="edge", concept='ml.random_forest')
def invalid_input(s):
    expect.raises(ValueError, s.fn('out_of_bag_average'), *([], 0))

@check("The calculation is repeatable", category="quality", concept='ml.random_forest')
def repeatable(s):
    first = s.call('out_of_bag_average', *([(0.2, {0, 1}), (0.8, set()), (0.6, {1, 2})], 0))
    expect.equal(first, s.call('out_of_bag_average', *([(0.2, {0, 1}), (0.8, set()), (0.6, {1, 2})], 0)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.random_forest')
def documented(s):
    expect.true(s.has_docstring('out_of_bag_average'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.random_forest')
def unchanged(s):
    s.expect_no_mutation('out_of_bag_average', *([(0.2, {0, 1}), (0.8, set()), (0.6, {1, 2})], 0))

@check("Hidden check", hidden=True, category='edge', concept='ml.oob_error', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('out_of_bag_average', *([(0.3, {0}), (0.7, {1}), (0.5, set())], 2)), {'oob_prediction': 0.5, 'trees_used': 3, 'trees_in_sample': 0})
