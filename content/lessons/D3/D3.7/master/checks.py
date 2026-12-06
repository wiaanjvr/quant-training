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

@check("Visible master case 1", category="correctness", concept='ml.svm_margin')
def visible_1(s):
    nested_close(s.call('tune_svm_boundary', *([{'c': 0.5, 'gamma': 0.1, 'validation_scores': [0.7, 0.72], 'support_vector_count': 12, 'calibration_gap': 0.03}, {'c': 5.0, 'gamma': 2.0, 'validation_scores': [0.715, 0.72], 'support_vector_count': 30, 'calibration_gap': 0.02}], 0.7, 20, 0.05, 0.01)), {'path': [{'c': 0.5, 'gamma': 0.1, 'mean_score': 0.71, 'support_vector_count': 12, 'calibration_gap': 0.03, 'eligible': True}, {'c': 5.0, 'gamma': 2.0, 'mean_score': 0.7175, 'support_vector_count': 30, 'calibration_gap': 0.02, 'eligible': False}], 'selected': {'c': 0.5, 'gamma': 0.1, 'mean_score': 0.71, 'support_vector_count': 12, 'calibration_gap': 0.03, 'eligible': True}, 'decision': 'research_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.svm_margin')
def invalid_input(s):
    expect.raises(ValueError, s.fn('tune_svm_boundary'), *([], 0.7, 10, 0.05, 0.01))

@check("The calculation is repeatable", category="quality", concept='ml.svm_margin')
def repeatable(s):
    first = s.call('tune_svm_boundary', *([{'c': 0.5, 'gamma': 0.1, 'validation_scores': [0.7, 0.72], 'support_vector_count': 12, 'calibration_gap': 0.03}, {'c': 5.0, 'gamma': 2.0, 'validation_scores': [0.715, 0.72], 'support_vector_count': 30, 'calibration_gap': 0.02}], 0.7, 20, 0.05, 0.01))
    expect.equal(first, s.call('tune_svm_boundary', *([{'c': 0.5, 'gamma': 0.1, 'validation_scores': [0.7, 0.72], 'support_vector_count': 12, 'calibration_gap': 0.03}, {'c': 5.0, 'gamma': 2.0, 'validation_scores': [0.715, 0.72], 'support_vector_count': 30, 'calibration_gap': 0.02}], 0.7, 20, 0.05, 0.01)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.svm_margin')
def documented(s):
    expect.true(s.has_docstring('tune_svm_boundary'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.svm_margin')
def unchanged(s):
    s.expect_no_mutation('tune_svm_boundary', *([{'c': 0.5, 'gamma': 0.1, 'validation_scores': [0.7, 0.72], 'support_vector_count': 12, 'calibration_gap': 0.03}, {'c': 5.0, 'gamma': 2.0, 'validation_scores': [0.715, 0.72], 'support_vector_count': 30, 'calibration_gap': 0.02}], 0.7, 20, 0.05, 0.01))

@check("Hidden check", hidden=True, category='edge', concept='ml.svm_regularisation', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('tune_svm_boundary', *([{'c': 10, 'gamma': 5, 'validation_scores': [0.8], 'support_vector_count': 5, 'calibration_gap': 0.2}], 0.7, 20, 0.05, 0.0)), {'path': [{'c': 10.0, 'gamma': 5.0, 'mean_score': 0.8, 'support_vector_count': 5, 'calibration_gap': 0.2, 'eligible': False}], 'selected': None, 'decision': 'baseline'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.svm_regularisation', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('tune_svm_boundary', *([{'c': 10, 'gamma': 5, 'validation_scores': [0.8], 'support_vector_count': 5, 'calibration_gap': 0.2}], 0.7, 20, 0.05, 0.0)), {'path': [{'c': 10.0, 'gamma': 5.0, 'mean_score': 0.8, 'support_vector_count': 5, 'calibration_gap': 0.2, 'eligible': False}], 'selected': None, 'decision': 'baseline'})
