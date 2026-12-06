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

@check("Visible master case 1", category="correctness", concept='ml.naive_bayes')
def visible_1(s):
    nested_close(s.call('rare_message_review', *([1, 0, 0, 0], [0.8, 0.6, 0.2, 0.1], [0.5, 0.75], 2, 0.5, 0.4)), {'selected': {'threshold': 0.75, 'alerts': 1, 'recall': 1.0, 'precision': 1.0}, 'candidate_metrics': [{'threshold': 0.5, 'alerts': 2, 'recall': 1.0, 'precision': 0.5}, {'threshold': 0.75, 'alerts': 1, 'recall': 1.0, 'precision': 1.0}], 'all_routine_accuracy': 0.75, 'calibration_gap': 0.175, 'decision': 'calibrated_alert'})

@check("Invalid domain input is rejected", category="edge", concept='ml.naive_bayes')
def invalid_input(s):
    expect.raises(ValueError, s.fn('rare_message_review'), *([], [], [0.5], 1, 0.5, 0.5))

@check("The calculation is repeatable", category="quality", concept='ml.naive_bayes')
def repeatable(s):
    first = s.call('rare_message_review', *([1, 0, 0, 0], [0.8, 0.6, 0.2, 0.1], [0.5, 0.75], 2, 0.5, 0.4))
    expect.equal(first, s.call('rare_message_review', *([1, 0, 0, 0], [0.8, 0.6, 0.2, 0.1], [0.5, 0.75], 2, 0.5, 0.4)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.naive_bayes')
def documented(s):
    expect.true(s.has_docstring('rare_message_review'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.naive_bayes')
def unchanged(s):
    s.expect_no_mutation('rare_message_review', *([1, 0, 0, 0], [0.8, 0.6, 0.2, 0.1], [0.5, 0.75], 2, 0.5, 0.4))

@check("Hidden check", hidden=True, category='edge', concept='ml.class_imbalance', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('rare_message_review', *([1, 0, 0], [0.1, 0.1, 0.1], [0.5], 0, 0.5, 0.1)), {'selected': {'threshold': 0.5, 'alerts': 0, 'recall': 0.0, 'precision': 0.0}, 'candidate_metrics': [{'threshold': 0.5, 'alerts': 0, 'recall': 0.0, 'precision': 0.0}], 'all_routine_accuracy': 0.6666666666666666, 'calibration_gap': 0.23333333333333334, 'decision': 'analyst_rule'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.class_imbalance', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('rare_message_review', *([1, 0, 0], [0.1, 0.1, 0.1], [0.5], 0, 0.5, 0.1)), {'selected': {'threshold': 0.5, 'alerts': 0, 'recall': 0.0, 'precision': 0.0}, 'candidate_metrics': [{'threshold': 0.5, 'alerts': 0, 'recall': 0.0, 'precision': 0.0}], 'all_routine_accuracy': 0.6666666666666666, 'calibration_gap': 0.23333333333333334, 'decision': 'analyst_rule'})
