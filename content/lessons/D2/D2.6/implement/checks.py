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

@check("Visible implement case 1", category="correctness", concept='ml.logistic_regression')
def visible_1(s):
    nested_close(s.call('sigmoid_and_log_loss', *(0.0,)), {'probability': 0.5, 'correct_class_loss': 0.6931471805599453, 'wrong_class_loss': 0.6931471805599453})

@check("Invalid domain input is rejected", category="edge", concept='ml.logistic_regression')
def invalid_input(s):
    expect.raises(ValueError, s.fn('sigmoid_and_log_loss'), *('bad',))

@check("The calculation is repeatable", category="quality", concept='ml.logistic_regression')
def repeatable(s):
    first = s.call('sigmoid_and_log_loss', *(0.0,))
    expect.equal(first, s.call('sigmoid_and_log_loss', *(0.0,)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.logistic_regression')
def documented(s):
    expect.true(s.has_docstring('sigmoid_and_log_loss'), "Document the public task contract.")

@check("Hidden check", hidden=True, category='edge', concept='ml.cross_entropy', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('sigmoid_and_log_loss', *(1.3862943611198906,)), {'probability': 0.8, 'correct_class_loss': 0.2231435513142097, 'wrong_class_loss': 1.6094379124341003})


@check("The task returns exactly the named evidence fields", category="quality", concept='ml.logistic_regression')
def exact_evidence_keys(s):
    got = s.call('sigmoid_and_log_loss', *(0.0,))
    expect.equal(set(got), {"probability", "correct_class_loss", "wrong_class_loss"}, what="result keys")
