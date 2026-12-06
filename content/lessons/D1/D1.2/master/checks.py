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

@check("Visible master case 1", category="correctness", concept='ml.train_test_split')
def visible_1(s):
    nested_close(s.call('evaluate_generalisation_proposal', *([{'train_end': '2024-12-31', 'test_start': '2025-01-01', 'actual': [10.0, 11.0], 'candidate': [10.0, 12.0], 'baseline': [9.0, 13.0]}], 0.5)), {'folds': 1, 'mean_rmse': 0.7071067811865476, 'mean_baseline_rmse': 1.5811388300841898, 'mean_improvement': 0.8740320488976422, 'rmse_by_fold': [0.7071067811865476], 'chronology_valid': True, 'decision': 'research_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.train_test_split')
def invalid_input(s):
    expect.raises(ValueError, s.fn('evaluate_generalisation_proposal'), *([], 0.1))

@check("The calculation is repeatable", category="quality", concept='ml.train_test_split')
def repeatable(s):
    first = s.call('evaluate_generalisation_proposal', *([{'train_end': '2024-12-31', 'test_start': '2025-01-01', 'actual': [10.0, 11.0], 'candidate': [10.0, 12.0], 'baseline': [9.0, 13.0]}], 0.5))
    expect.equal(first, s.call('evaluate_generalisation_proposal', *([{'train_end': '2024-12-31', 'test_start': '2025-01-01', 'actual': [10.0, 11.0], 'candidate': [10.0, 12.0], 'baseline': [9.0, 13.0]}], 0.5)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.train_test_split')
def documented(s):
    expect.true(s.has_docstring('evaluate_generalisation_proposal'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.train_test_split')
def unchanged(s):
    s.expect_no_mutation('evaluate_generalisation_proposal', *([{'train_end': '2024-12-31', 'test_start': '2025-01-01', 'actual': [10.0, 11.0], 'candidate': [10.0, 12.0], 'baseline': [9.0, 13.0]}], 0.5))

@check("Hidden check", hidden=True, category='edge', concept='ml.sklearn_api', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('evaluate_generalisation_proposal', *([{'train_end': '2025-02-01', 'test_start': '2025-01-01', 'actual': [1], 'candidate': [0], 'baseline': [1]}], 0.0)), {'folds': 1, 'mean_rmse': 1.0, 'mean_baseline_rmse': 0.0, 'mean_improvement': -1.0, 'rmse_by_fold': [1.0], 'chronology_valid': False, 'decision': 'baseline'})

@check("Hidden check", hidden=True, category='numerical', concept='ml.sklearn_api', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_2(s):
    nested_close(s.call('evaluate_generalisation_proposal', *([{'train_end': '2024-12-31', 'test_start': '2025-01-01', 'actual': [4], 'candidate': [3], 'baseline': [3]}], 0.0)), {'folds': 1, 'mean_rmse': 1.0, 'mean_baseline_rmse': 1.0, 'mean_improvement': 0.0, 'rmse_by_fold': [1.0], 'chronology_valid': True, 'decision': 'research_candidate'})
