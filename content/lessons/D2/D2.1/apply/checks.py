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

@check("Visible apply case 1", category="correctness", concept='ml.normal_equations')
def visible_1(s):
    nested_close(s.call('fit_line_by_gradient_descent', *([-1.0, 0.0, 1.0], [-1.0, 1.0, 3.0], 0.5, 10)), {'intercept': 0.9990234375, 'slope': 1.998046875, 'losses': [0.4583333333333333, 0.11458333333333333, 0.028645833333333332, 0.007161458333333333, 0.0017903645833333333, 0.0004475911458333333, 0.00011189778645833333, 2.7974446614583332e-05, 6.993611653645833e-06, 1.7484029134114583e-06]})

@check("Invalid domain input is rejected", category="edge", concept='ml.normal_equations')
def invalid_input(s):
    expect.raises(ValueError, s.fn('fit_line_by_gradient_descent'), *([1.0, 1.0], [1.0, 2.0], 0.1, 5))

@check("The calculation is repeatable", category="quality", concept='ml.normal_equations')
def repeatable(s):
    first = s.call('fit_line_by_gradient_descent', *([-1.0, 0.0, 1.0], [-1.0, 1.0, 3.0], 0.5, 10))
    expect.equal(first, s.call('fit_line_by_gradient_descent', *([-1.0, 0.0, 1.0], [-1.0, 1.0, 3.0], 0.5, 10)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.normal_equations')
def documented(s):
    expect.true(s.has_docstring('fit_line_by_gradient_descent'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.normal_equations')
def unchanged(s):
    s.expect_no_mutation('fit_line_by_gradient_descent', *([-1.0, 0.0, 1.0], [-1.0, 1.0, 3.0], 0.5, 10))

@check("Hidden check", hidden=True, category='edge', concept='ml.regression_metrics', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('fit_line_by_gradient_descent', *([0.0, 2.0], [2.0, 6.0], 0.5, 4)), {'intercept': 1.875, 'slope': 1.875, 'losses': [2.5, 0.625, 0.15625, 0.0390625]})
