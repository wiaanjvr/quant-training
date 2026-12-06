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

@check("Visible implement case 1", category="correctness", concept='ml.learning_paradigms')
def visible_1(s):
    nested_close(s.call('classify_learning_request', *('all', False)), 'supervised')

@check("Visible implement case 2", category="correctness", concept='ml.learning_paradigms')
def visible_2(s):
    nested_close(s.call('classify_learning_request', *('some', False)), 'semi-supervised')

@check("Visible implement case 3", category="correctness", concept='ml.learning_paradigms')
def visible_3(s):
    nested_close(s.call('classify_learning_request', *('none', True)), 'reinforcement')

@check("Invalid domain input is rejected", category="edge", concept='ml.learning_paradigms')
def invalid_input(s):
    expect.raises(ValueError, s.fn('classify_learning_request'), *('labelled', False))

@check("The calculation is repeatable", category="quality", concept='ml.learning_paradigms')
def repeatable(s):
    first = s.call('classify_learning_request', *('all', False))
    expect.equal(first, s.call('classify_learning_request', *('all', False)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.learning_paradigms')
def documented(s):
    expect.true(s.has_docstring('classify_learning_request'), "Document the public task contract.")

@check("Hidden check", hidden=True, category='edge', concept='ml.problem_framing', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('classify_learning_request', *('none', False)), 'unsupervised')
