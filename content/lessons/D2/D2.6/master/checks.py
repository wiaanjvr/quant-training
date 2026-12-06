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

@check("Visible master case 1", category="correctness", concept='ml.logistic_regression')
def visible_1(s):
    nested_close(s.call('choose_dividend_alert_threshold', *([1, 0, 1, 0], [0.8, 0.7, 0.4, 0.2], [0.3, 0.5, 0.8], 2, 0.3)), {'threshold': 0.8, 'alerts': 1, 'precision': 1.0, 'recall': 0.5, 'f2': 0.5555555555555556, 'brier': 0.2325, 'candidate_metrics': [{'threshold': 0.3, 'alerts': 3, 'precision': 0.6666666666666666, 'recall': 1.0, 'f2': 0.9090909090909091}, {'threshold': 0.5, 'alerts': 2, 'precision': 0.5, 'recall': 0.5, 'f2': 0.5}, {'threshold': 0.8, 'alerts': 1, 'precision': 1.0, 'recall': 0.5, 'f2': 0.5555555555555556}], 'decision': 'adviser_review'})

@check("Invalid domain input is rejected", category="edge", concept='ml.logistic_regression')
def invalid_input(s):
    expect.raises(ValueError, s.fn('choose_dividend_alert_threshold'), *([], [], [0.5], 2, 0.1))

@check("The calculation is repeatable", category="quality", concept='ml.logistic_regression')
def repeatable(s):
    first = s.call('choose_dividend_alert_threshold', *([1, 0, 1, 0], [0.8, 0.7, 0.4, 0.2], [0.3, 0.5, 0.8], 2, 0.3))
    expect.equal(first, s.call('choose_dividend_alert_threshold', *([1, 0, 1, 0], [0.8, 0.7, 0.4, 0.2], [0.3, 0.5, 0.8], 2, 0.3)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.logistic_regression')
def documented(s):
    expect.true(s.has_docstring('choose_dividend_alert_threshold'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.logistic_regression')
def unchanged(s):
    s.expect_no_mutation('choose_dividend_alert_threshold', *([1, 0, 1, 0], [0.8, 0.7, 0.4, 0.2], [0.3, 0.5, 0.8], 2, 0.3))

@check("Hidden check", hidden=True, category='edge', concept='ml.calibration', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('choose_dividend_alert_threshold', *([0, 0], [0.9, 0.8], [0.7], 0, 0.1)), {'threshold': None, 'alerts': 0, 'precision': 0.0, 'recall': 0.0, 'f2': 0.0, 'brier': 0.725, 'candidate_metrics': [{'threshold': 0.7, 'alerts': 2, 'precision': 0.0, 'recall': 0.0, 'f2': 0.0}], 'decision': 'analyst_rule'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.calibration', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('choose_dividend_alert_threshold', *([0, 0], [0.9, 0.8], [0.7], 0, 0.1)), {'threshold': None, 'alerts': 0, 'precision': 0.0, 'recall': 0.0, 'f2': 0.0, 'brier': 0.725, 'candidate_metrics': [{'threshold': 0.7, 'alerts': 2, 'precision': 0.0, 'recall': 0.0, 'f2': 0.0}], 'decision': 'analyst_rule'})
