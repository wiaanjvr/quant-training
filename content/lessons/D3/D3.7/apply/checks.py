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

@check("Visible apply case 1", category="correctness", concept='ml.svm_margin')
def visible_1(s):
    nested_close(s.call('kernel_svm_decision_score', *([{'features': [0.0], 'label': 1, 'alpha': 1.0}], [1.0], 0.0, 0.5)), {'score': 0.6065306597126334, 'class': 1})

@check("Visible apply case 2", category="correctness", concept='ml.svm_margin')
def visible_2(s):
    nested_close(s.call('kernel_svm_decision_score', *([{'features': [0.0], 'label': -1, 'alpha': 1.0}], [0.0], 0.2, 1.0)), {'score': -0.8, 'class': 0})

@check("Invalid domain input is rejected", category="edge", concept='ml.svm_margin')
def invalid_input(s):
    expect.raises(ValueError, s.fn('kernel_svm_decision_score'), *([], [1.0], 0.0, 0.5))

@check("The calculation is repeatable", category="quality", concept='ml.svm_margin')
def repeatable(s):
    first = s.call('kernel_svm_decision_score', *([{'features': [0.0], 'label': 1, 'alpha': 1.0}], [1.0], 0.0, 0.5))
    expect.equal(first, s.call('kernel_svm_decision_score', *([{'features': [0.0], 'label': 1, 'alpha': 1.0}], [1.0], 0.0, 0.5)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.svm_margin')
def documented(s):
    expect.true(s.has_docstring('kernel_svm_decision_score'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.svm_margin')
def unchanged(s):
    s.expect_no_mutation('kernel_svm_decision_score', *([{'features': [0.0], 'label': 1, 'alpha': 1.0}], [1.0], 0.0, 0.5))

@check("Hidden check", hidden=True, category='edge', concept='ml.svm_regularisation', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('kernel_svm_decision_score', *([{'features': [1.0], 'label': 1, 'alpha': 0.5}, {'features': [-1.0], 'label': -1, 'alpha': 0.5}], [0.0], 0.0, 1.0)), {'score': 0.0, 'class': 1})
