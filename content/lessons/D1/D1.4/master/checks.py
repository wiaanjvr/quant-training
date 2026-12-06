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

@check("Visible master case 1", category="correctness", concept='ml.target_leakage')
def visible_1(s):
    nested_close(s.call('leakage_audit_report', *([{'decision_date': '2024-06-30', 'features': [{'name': 'debt', 'available_on': '2024-06-15', 'source_type': 'filing'}], 'preprocessing_scope': 'train_only', 'reported_accuracy': 0.75, 'clean_accuracy': 0.72}], 0.7)), {'folds': 1, 'leaked_features': [], 'accuracy_drop_by_fold': [0.03], 'mean_accuracy_drop': 0.03, 'any_temporal_leak': False, 'any_preprocessing_leak': False, 'deployment': 'research_only'})

@check("Invalid domain input is rejected", category="edge", concept='ml.target_leakage')
def invalid_input(s):
    expect.raises(ValueError, s.fn('leakage_audit_report'), *([], 0.7))

@check("The calculation is repeatable", category="quality", concept='ml.target_leakage')
def repeatable(s):
    first = s.call('leakage_audit_report', *([{'decision_date': '2024-06-30', 'features': [{'name': 'debt', 'available_on': '2024-06-15', 'source_type': 'filing'}], 'preprocessing_scope': 'train_only', 'reported_accuracy': 0.75, 'clean_accuracy': 0.72}], 0.7))
    expect.equal(first, s.call('leakage_audit_report', *([{'decision_date': '2024-06-30', 'features': [{'name': 'debt', 'available_on': '2024-06-15', 'source_type': 'filing'}], 'preprocessing_scope': 'train_only', 'reported_accuracy': 0.75, 'clean_accuracy': 0.72}], 0.7)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.target_leakage')
def documented(s):
    expect.true(s.has_docstring('leakage_audit_report'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.target_leakage')
def unchanged(s):
    s.expect_no_mutation('leakage_audit_report', *([{'decision_date': '2024-06-30', 'features': [{'name': 'debt', 'available_on': '2024-06-15', 'source_type': 'filing'}], 'preprocessing_scope': 'train_only', 'reported_accuracy': 0.75, 'clean_accuracy': 0.72}], 0.7))

@check("Hidden check", hidden=True, category='edge', concept='ml.pipelines', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('leakage_audit_report', *([{'decision_date': '2024-06-30', 'features': [{'name': 'cut_result', 'available_on': '2024-07-02', 'source_type': 'post_event'}], 'preprocessing_scope': 'all_rows', 'reported_accuracy': 0.94, 'clean_accuracy': 0.71}], 0.75)), {'folds': 1, 'leaked_features': ['cut_result'], 'accuracy_drop_by_fold': [0.23], 'mean_accuracy_drop': 0.23, 'any_temporal_leak': True, 'any_preprocessing_leak': True, 'deployment': 'reject'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.pipelines', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('leakage_audit_report', *([{'decision_date': '2024-06-30', 'features': [{'name': 'cut_result', 'available_on': '2024-07-02', 'source_type': 'post_event'}], 'preprocessing_scope': 'all_rows', 'reported_accuracy': 0.94, 'clean_accuracy': 0.71}], 0.75)), {'folds': 1, 'leaked_features': ['cut_result'], 'accuracy_drop_by_fold': [0.23], 'mean_accuracy_drop': 0.23, 'any_temporal_leak': True, 'any_preprocessing_leak': True, 'deployment': 'reject'})
