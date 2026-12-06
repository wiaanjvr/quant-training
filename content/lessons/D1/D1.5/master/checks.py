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

@check("Visible master case 1", category="correctness", concept='ml.kfold')
def visible_1(s):
    nested_close(s.call('cross_validation_evidence', *([{'candidate': [0.71, 0.73], 'baseline': [0.7, 0.71], 'train_end': '2024-Q4', 'test_start': '2025-Q1', 'company_overlap': []}], 0.005, 2.0)), {'folds': 1, 'paired_gaps': [0.01, 0.02], 'mean_gap': 0.015, 'gap_sd': 0.007071067811865475, 'standard_error': 0.005, 'chronology_ok': True, 'grouped_ok': True, 'decision': 'research_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.kfold')
def invalid_input(s):
    expect.raises(ValueError, s.fn('cross_validation_evidence'), *([], 0.01, 2.0))

@check("The calculation is repeatable", category="quality", concept='ml.kfold')
def repeatable(s):
    first = s.call('cross_validation_evidence', *([{'candidate': [0.71, 0.73], 'baseline': [0.7, 0.71], 'train_end': '2024-Q4', 'test_start': '2025-Q1', 'company_overlap': []}], 0.005, 2.0))
    expect.equal(first, s.call('cross_validation_evidence', *([{'candidate': [0.71, 0.73], 'baseline': [0.7, 0.71], 'train_end': '2024-Q4', 'test_start': '2025-Q1', 'company_overlap': []}], 0.005, 2.0)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.kfold')
def documented(s):
    expect.true(s.has_docstring('cross_validation_evidence'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.kfold')
def unchanged(s):
    s.expect_no_mutation('cross_validation_evidence', *([{'candidate': [0.71, 0.73], 'baseline': [0.7, 0.71], 'train_end': '2024-Q4', 'test_start': '2025-Q1', 'company_overlap': []}], 0.005, 2.0))

@check("Hidden check", hidden=True, category='edge', concept='ml.cv_uncertainty', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('cross_validation_evidence', *([{'candidate': [0.72], 'baseline': [0.7], 'train_end': '2025-Q2', 'test_start': '2025-Q1', 'company_overlap': ['Alden']}], 0.0, 1.0)), {'folds': 1, 'paired_gaps': [0.02], 'mean_gap': 0.02, 'gap_sd': 0.0, 'standard_error': 0.0, 'chronology_ok': False, 'grouped_ok': False, 'decision': 'baseline'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.cv_uncertainty', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('cross_validation_evidence', *([{'candidate': [0.72], 'baseline': [0.7], 'train_end': '2025-Q2', 'test_start': '2025-Q1', 'company_overlap': ['Alden']}], 0.0, 1.0)), {'folds': 1, 'paired_gaps': [0.02], 'mean_gap': 0.02, 'gap_sd': 0.0, 'standard_error': 0.0, 'chronology_ok': False, 'grouped_ok': False, 'decision': 'baseline'})
