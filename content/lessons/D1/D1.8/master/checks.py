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

@check("Visible master case 1", category="correctness", concept='ml.grid_random_search')
def visible_1(s):
    nested_close(s.call('hyperparameter_governance', *([{'trials': [{'params': {'alpha': 0.1}, 'scores': [0.6, 0.62]}, {'params': {'alpha': 1}, 'scores': [0.65, 0.63]}], 'outer_score': 0.67, 'baseline': 0.62}], 10, 8, 2026, 0.01)), {'selected_params': [{'alpha': 1}], 'mean_outer_improvement': 0.05, 'selection_concentration': 1.0, 'budget_ok': True, 'reproducible': True, 'decision': 'research_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.grid_random_search')
def invalid_input(s):
    expect.raises(ValueError, s.fn('hyperparameter_governance'), *([], 10, 8, 2026, 0.01))

@check("The calculation is repeatable", category="quality", concept='ml.grid_random_search')
def repeatable(s):
    first = s.call('hyperparameter_governance', *([{'trials': [{'params': {'alpha': 0.1}, 'scores': [0.6, 0.62]}, {'params': {'alpha': 1}, 'scores': [0.65, 0.63]}], 'outer_score': 0.67, 'baseline': 0.62}], 10, 8, 2026, 0.01))
    expect.equal(first, s.call('hyperparameter_governance', *([{'trials': [{'params': {'alpha': 0.1}, 'scores': [0.6, 0.62]}, {'params': {'alpha': 1}, 'scores': [0.65, 0.63]}], 'outer_score': 0.67, 'baseline': 0.62}], 10, 8, 2026, 0.01)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.grid_random_search')
def documented(s):
    expect.true(s.has_docstring('hyperparameter_governance'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.grid_random_search')
def unchanged(s):
    s.expect_no_mutation('hyperparameter_governance', *([{'trials': [{'params': {'alpha': 0.1}, 'scores': [0.6, 0.62]}, {'params': {'alpha': 1}, 'scores': [0.65, 0.63]}], 'outer_score': 0.67, 'baseline': 0.62}], 10, 8, 2026, 0.01))

@check("Hidden check", hidden=True, category='edge', concept='ml.bayesian_tuning', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('hyperparameter_governance', *([{'trials': [{'params': {'depth': 3}, 'scores': [0.7]}], 'outer_score': 0.8, 'baseline': 0.7}], 10, 25, 0, 0.01)), {'selected_params': [{'depth': 3}], 'mean_outer_improvement': 0.1, 'selection_concentration': 1.0, 'budget_ok': False, 'reproducible': False, 'decision': 'baseline'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.bayesian_tuning', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('hyperparameter_governance', *([{'trials': [{'params': {'depth': 3}, 'scores': [0.7]}], 'outer_score': 0.8, 'baseline': 0.7}], 10, 25, 0, 0.01)), {'selected_params': [{'depth': 3}], 'mean_outer_improvement': 0.1, 'selection_concentration': 1.0, 'budget_ok': False, 'reproducible': False, 'decision': 'baseline'})
