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

@check("Visible master case 1", category="correctness", concept='ml.knn')
def visible_1(s):
    nested_close(s.call('select_knn_configuration', *([([0], 'a'), ([1], 'a'), ([9], 'b')], [([0.2], 'a'), ([8], 'b')], [1, 3], 0.0, [2])), {'scores': [{'k': 1, 'accuracy': 1.0}, {'k': 3, 'accuracy': 0.5}], 'chosen_k': 1, 'review_prediction': 'a', 'review_neighbours': ['a'], 'decision': 'research_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.knn')
def invalid_input(s):
    expect.raises(ValueError, s.fn('select_knn_configuration'), *([], [], [1], 0.0, []))

@check("The calculation is repeatable", category="quality", concept='ml.knn')
def repeatable(s):
    first = s.call('select_knn_configuration', *([([0], 'a'), ([1], 'a'), ([9], 'b')], [([0.2], 'a'), ([8], 'b')], [1, 3], 0.0, [2]))
    expect.equal(first, s.call('select_knn_configuration', *([([0], 'a'), ([1], 'a'), ([9], 'b')], [([0.2], 'a'), ([8], 'b')], [1, 3], 0.0, [2])), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.knn')
def documented(s):
    expect.true(s.has_docstring('select_knn_configuration'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.knn')
def unchanged(s):
    s.expect_no_mutation('select_knn_configuration', *([([0], 'a'), ([1], 'a'), ([9], 'b')], [([0.2], 'a'), ([8], 'b')], [1, 3], 0.0, [2]))

@check("Hidden check", hidden=True, category='edge', concept='ml.kfold', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('select_knn_configuration', *([([0], 'a'), ([1], 'a'), ([9], 'b')], [([0], 'a'), ([9], 'b')], [3], 0.0, [5])), {'scores': [{'k': 3, 'accuracy': 0.5}], 'chosen_k': 3, 'review_prediction': 'a', 'review_neighbours': ['a', 'b', 'a'], 'decision': 'research_candidate'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.kfold', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('select_knn_configuration', *([([0], 'a'), ([1], 'a'), ([9], 'b')], [([0], 'a'), ([9], 'b')], [3], 0.0, [5])), {'scores': [{'k': 3, 'accuracy': 0.5}], 'chosen_k': 3, 'review_prediction': 'a', 'review_neighbours': ['a', 'b', 'a'], 'decision': 'research_candidate'})
