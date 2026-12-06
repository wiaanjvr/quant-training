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

@check("Visible master case 1", category="correctness", concept='ml.xgboost')
def visible_1(s):
    nested_close(s.call('select_boosting_library', *({'xgboost': {'fold_scores': [0.72, 0.73], 'trial_count': 20, 'categorical_safe': True, 'runtime_seconds': 12}, 'lightgbm': {'fold_scores': [0.73, 0.74], 'trial_count': 20, 'categorical_safe': True, 'runtime_seconds': 8}, 'catboost': {'fold_scores': [0.8, 0.71], 'trial_count': 30, 'categorical_safe': True, 'runtime_seconds': 15}}, [0.7, 0.7], 20, 0.02, 0.02)), {'candidates': {'xgboost': {'mean_gap': 0.025, 'standard_error': 0.005, 'runtime_seconds': 12.0, 'categorical_safe': True, 'budget_ok': True, 'eligible': True}, 'lightgbm': {'mean_gap': 0.035, 'standard_error': 0.005, 'runtime_seconds': 8.0, 'categorical_safe': True, 'budget_ok': True, 'eligible': True}, 'catboost': {'mean_gap': 0.055, 'standard_error': 0.045, 'runtime_seconds': 15.0, 'categorical_safe': True, 'budget_ok': False, 'eligible': False}}, 'chosen': 'lightgbm', 'refused': ['catboost'], 'decision': 'research_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.xgboost')
def invalid_input(s):
    expect.raises(ValueError, s.fn('select_boosting_library'), *({}, [0.7], 10, 0.01, 0.01))

@check("The calculation is repeatable", category="quality", concept='ml.xgboost')
def repeatable(s):
    first = s.call('select_boosting_library', *({'xgboost': {'fold_scores': [0.72, 0.73], 'trial_count': 20, 'categorical_safe': True, 'runtime_seconds': 12}, 'lightgbm': {'fold_scores': [0.73, 0.74], 'trial_count': 20, 'categorical_safe': True, 'runtime_seconds': 8}, 'catboost': {'fold_scores': [0.8, 0.71], 'trial_count': 30, 'categorical_safe': True, 'runtime_seconds': 15}}, [0.7, 0.7], 20, 0.02, 0.02))
    expect.equal(first, s.call('select_boosting_library', *({'xgboost': {'fold_scores': [0.72, 0.73], 'trial_count': 20, 'categorical_safe': True, 'runtime_seconds': 12}, 'lightgbm': {'fold_scores': [0.73, 0.74], 'trial_count': 20, 'categorical_safe': True, 'runtime_seconds': 8}, 'catboost': {'fold_scores': [0.8, 0.71], 'trial_count': 30, 'categorical_safe': True, 'runtime_seconds': 15}}, [0.7, 0.7], 20, 0.02, 0.02)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.xgboost')
def documented(s):
    expect.true(s.has_docstring('select_boosting_library'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.xgboost')
def unchanged(s):
    s.expect_no_mutation('select_boosting_library', *({'xgboost': {'fold_scores': [0.72, 0.73], 'trial_count': 20, 'categorical_safe': True, 'runtime_seconds': 12}, 'lightgbm': {'fold_scores': [0.73, 0.74], 'trial_count': 20, 'categorical_safe': True, 'runtime_seconds': 8}, 'catboost': {'fold_scores': [0.8, 0.71], 'trial_count': 30, 'categorical_safe': True, 'runtime_seconds': 15}}, [0.7, 0.7], 20, 0.02, 0.02))

@check("Hidden check", hidden=True, category='edge', concept='ml.gbm_tuning', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('select_boosting_library', *({'catboost': {'fold_scores': [0.72], 'trial_count': 10, 'categorical_safe': False, 'runtime_seconds': 5}}, [0.7], 10, 0.01, 0.1)), {'candidates': {'catboost': {'mean_gap': 0.02, 'standard_error': 0.0, 'runtime_seconds': 5.0, 'categorical_safe': False, 'budget_ok': True, 'eligible': False}}, 'chosen': 'baseline', 'refused': ['catboost'], 'decision': 'baseline'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.gbm_tuning', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('select_boosting_library', *({'catboost': {'fold_scores': [0.72], 'trial_count': 10, 'categorical_safe': False, 'runtime_seconds': 5}}, [0.7], 10, 0.01, 0.1)), {'candidates': {'catboost': {'mean_gap': 0.02, 'standard_error': 0.0, 'runtime_seconds': 5.0, 'categorical_safe': False, 'budget_ok': True, 'eligible': False}}, 'chosen': 'baseline', 'refused': ['catboost'], 'decision': 'baseline'})
