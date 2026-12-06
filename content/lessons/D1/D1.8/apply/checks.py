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

@check("Visible apply case 1", category="correctness", concept='ml.grid_random_search')
def visible_1(s):
    nested_close(s.call('evaluate_nested_trials', *([{'trials': [{'params': {'alpha': 0.1}, 'scores': [0.61, 0.63]}, {'params': {'alpha': 1.0}, 'scores': [0.67, 0.65]}], 'outer_score': 0.64, 'baseline': 0.61}],)), {'folds': [{'params': {'alpha': 1.0}, 'inner_mean': 0.66, 'outer_score': 0.64, 'baseline': 0.61, 'outer_improvement': 0.03}], 'mean_outer_improvement': 0.03})

@check("Invalid domain input is rejected", category="edge", concept='ml.grid_random_search')
def invalid_input(s):
    expect.raises(ValueError, s.fn('evaluate_nested_trials'), *([],))

@check("The calculation is repeatable", category="quality", concept='ml.grid_random_search')
def repeatable(s):
    first = s.call('evaluate_nested_trials', *([{'trials': [{'params': {'alpha': 0.1}, 'scores': [0.61, 0.63]}, {'params': {'alpha': 1.0}, 'scores': [0.67, 0.65]}], 'outer_score': 0.64, 'baseline': 0.61}],))
    expect.equal(first, s.call('evaluate_nested_trials', *([{'trials': [{'params': {'alpha': 0.1}, 'scores': [0.61, 0.63]}, {'params': {'alpha': 1.0}, 'scores': [0.67, 0.65]}], 'outer_score': 0.64, 'baseline': 0.61}],)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.grid_random_search')
def documented(s):
    expect.true(s.has_docstring('evaluate_nested_trials'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.grid_random_search')
def unchanged(s):
    s.expect_no_mutation('evaluate_nested_trials', *([{'trials': [{'params': {'alpha': 0.1}, 'scores': [0.61, 0.63]}, {'params': {'alpha': 1.0}, 'scores': [0.67, 0.65]}], 'outer_score': 0.64, 'baseline': 0.61}],))

@check("Hidden check", hidden=True, category='edge', concept='ml.bayesian_tuning', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('evaluate_nested_trials', *([{'trials': [{'params': {'depth': 2}, 'scores': [0.7]}], 'outer_score': 0.68, 'baseline': 0.69}],)), {'folds': [{'params': {'depth': 2}, 'inner_mean': 0.7, 'outer_score': 0.68, 'baseline': 0.69, 'outer_improvement': -0.01}], 'mean_outer_improvement': -0.01})
