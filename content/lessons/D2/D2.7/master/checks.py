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

@check("Visible master case 1", category="correctness", concept='ml.glm')
def visible_1(s):
    nested_close(s.call('poisson_operations_review', *([1, 1], [1000, 1000], [2, 2], [2000, 2000], 0.002)), {'rate': 0.001, 'expected_counts': [2.0, 2.0], 'model_deviance': 0.0, 'baseline_deviance': 2.4548225555204377, 'dispersion': 0.0, 'decision': 'baseline'})

@check("Invalid domain input is rejected", category="edge", concept='ml.glm')
def invalid_input(s):
    expect.raises(ValueError, s.fn('poisson_operations_review'), *([], [], [1], [1], 0.1))

@check("The calculation is repeatable", category="quality", concept='ml.glm')
def repeatable(s):
    first = s.call('poisson_operations_review', *([1, 1], [1000, 1000], [2, 2], [2000, 2000], 0.002))
    expect.equal(first, s.call('poisson_operations_review', *([1, 1], [1000, 1000], [2, 2], [2000, 2000], 0.002)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.glm')
def documented(s):
    expect.true(s.has_docstring('poisson_operations_review'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.glm')
def unchanged(s):
    s.expect_no_mutation('poisson_operations_review', *([1, 1], [1000, 1000], [2, 2], [2000, 2000], 0.002))

@check("Hidden check", hidden=True, category='edge', concept='ml.deviance', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('poisson_operations_review', *([1], [10], [3], [30], 0.05)), {'rate': 0.1, 'expected_counts': [3.0], 'model_deviance': 0.0, 'baseline_deviance': 1.1588830833596715, 'dispersion': 0.0, 'decision': 'baseline'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.deviance', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('poisson_operations_review', *([1], [10], [3], [30], 0.05)), {'rate': 0.1, 'expected_counts': [3.0], 'model_deviance': 0.0, 'baseline_deviance': 1.1588830833596715, 'dispersion': 0.0, 'decision': 'baseline'})
