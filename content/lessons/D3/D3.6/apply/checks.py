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

@check("Visible apply case 1", category="correctness", concept='ml.xgboost')
def visible_1(s):
    nested_close(s.call('compare_boosting_fold_scores', *({'xgboost': [0.71, 0.72], 'lightgbm': [0.72, 0.73]}, [0.7, 0.7], {'xgboost': 20, 'lightgbm': 20}, 20)), {'libraries': {'xgboost': {'mean_gap': 0.015, 'gap_sd': 0.007071067811865475, 'standard_error': 0.005}, 'lightgbm': {'mean_gap': 0.025, 'gap_sd': 0.007071067811865475, 'standard_error': 0.005}}, 'trial_counts': {'xgboost': 20, 'lightgbm': 20}, 'budget_fair': True})

@check("Invalid domain input is rejected", category="edge", concept='ml.xgboost')
def invalid_input(s):
    expect.raises(ValueError, s.fn('compare_boosting_fold_scores'), *({}, [0.7], {}, 10))

@check("The calculation is repeatable", category="quality", concept='ml.xgboost')
def repeatable(s):
    first = s.call('compare_boosting_fold_scores', *({'xgboost': [0.71, 0.72], 'lightgbm': [0.72, 0.73]}, [0.7, 0.7], {'xgboost': 20, 'lightgbm': 20}, 20))
    expect.equal(first, s.call('compare_boosting_fold_scores', *({'xgboost': [0.71, 0.72], 'lightgbm': [0.72, 0.73]}, [0.7, 0.7], {'xgboost': 20, 'lightgbm': 20}, 20)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.xgboost')
def documented(s):
    expect.true(s.has_docstring('compare_boosting_fold_scores'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.xgboost')
def unchanged(s):
    s.expect_no_mutation('compare_boosting_fold_scores', *({'xgboost': [0.71, 0.72], 'lightgbm': [0.72, 0.73]}, [0.7, 0.7], {'xgboost': 20, 'lightgbm': 20}, 20))

@check("Hidden check", hidden=True, category='edge', concept='ml.gbm_tuning', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('compare_boosting_fold_scores', *({'catboost': [0.72]}, [0.7], {'catboost': 15}, 10)), {'libraries': {'catboost': {'mean_gap': 0.02, 'gap_sd': 0.0, 'standard_error': 0.0}}, 'trial_counts': {'catboost': 15}, 'budget_fair': False})
