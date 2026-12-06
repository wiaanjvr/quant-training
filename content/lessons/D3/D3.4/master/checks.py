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

@check("Visible master case 1", category="correctness", concept='ml.random_forest')
def visible_1(s):
    nested_close(s.call('forest_reliability_review', *([0.8, 0.2], [0.9, 0.1], [1, 0], [0.1, 0.2], [{'feature': 'roe', 'baseline_loss': 0.2, 'permuted_loss': 0.27}], 0.01, 0.1)), {'metrics': {'forest_brier': 0.04, 'single_tree_brier': 0.01, 'oob_mean_loss': 0.15}, 'importance': [{'feature': 'roe', 'importance': 0.07}], 'outperforms_single_tree': False, 'calibration_gap': 0.0, 'decision': 'baseline'})

@check("Invalid domain input is rejected", category="edge", concept='ml.random_forest')
def invalid_input(s):
    expect.raises(ValueError, s.fn('forest_reliability_review'), *([], [], [], [], [], 0.01, 0.1))

@check("The calculation is repeatable", category="quality", concept='ml.random_forest')
def repeatable(s):
    first = s.call('forest_reliability_review', *([0.8, 0.2], [0.9, 0.1], [1, 0], [0.1, 0.2], [{'feature': 'roe', 'baseline_loss': 0.2, 'permuted_loss': 0.27}], 0.01, 0.1))
    expect.equal(first, s.call('forest_reliability_review', *([0.8, 0.2], [0.9, 0.1], [1, 0], [0.1, 0.2], [{'feature': 'roe', 'baseline_loss': 0.2, 'permuted_loss': 0.27}], 0.01, 0.1)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.random_forest')
def documented(s):
    expect.true(s.has_docstring('forest_reliability_review'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.random_forest')
def unchanged(s):
    s.expect_no_mutation('forest_reliability_review', *([0.8, 0.2], [0.9, 0.1], [1, 0], [0.1, 0.2], [{'feature': 'roe', 'baseline_loss': 0.2, 'permuted_loss': 0.27}], 0.01, 0.1))

@check("Hidden check", hidden=True, category='edge', concept='ml.impurity_importance', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('forest_reliability_review', *([0.8, 0.1], [0.5, 0.5], [1, 0], [0.3], [{'feature': 'debt', 'baseline_loss': 0.3, 'permuted_loss': 0.35}], 0.1, 0.1)), {'metrics': {'forest_brier': 0.025, 'single_tree_brier': 0.25, 'oob_mean_loss': 0.3}, 'importance': [{'feature': 'debt', 'importance': 0.05}], 'outperforms_single_tree': True, 'calibration_gap': 0.05, 'decision': 'research_candidate'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.impurity_importance', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('forest_reliability_review', *([0.8, 0.1], [0.5, 0.5], [1, 0], [0.3], [{'feature': 'debt', 'baseline_loss': 0.3, 'permuted_loss': 0.35}], 0.1, 0.1)), {'metrics': {'forest_brier': 0.025, 'single_tree_brier': 0.25, 'oob_mean_loss': 0.3}, 'importance': [{'feature': 'debt', 'importance': 0.05}], 'outperforms_single_tree': True, 'calibration_gap': 0.05, 'decision': 'research_candidate'})
