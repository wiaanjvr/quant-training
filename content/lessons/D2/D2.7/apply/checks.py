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

@check("Visible apply case 1", category="correctness", concept='ml.glm')
def visible_1(s):
    nested_close(s.call('poisson_rate_forecast', *([1, 4], [1000.0, 5000.0], [2000.0, 6000.0], 'messages')), {'rate': 0.0008333333333333334, 'expected': [1.6666666666666667, 5.0], 'deviance': 0.038067157425868525, 'exposure_units': 'messages'})

@check("Invalid domain input is rejected", category="edge", concept='ml.glm')
def invalid_input(s):
    expect.raises(ValueError, s.fn('poisson_rate_forecast'), *([], [], [], 'messages'))

@check("The calculation is repeatable", category="quality", concept='ml.glm')
def repeatable(s):
    first = s.call('poisson_rate_forecast', *([1, 4], [1000.0, 5000.0], [2000.0, 6000.0], 'messages'))
    expect.equal(first, s.call('poisson_rate_forecast', *([1, 4], [1000.0, 5000.0], [2000.0, 6000.0], 'messages')), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.glm')
def documented(s):
    expect.true(s.has_docstring('poisson_rate_forecast'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.glm')
def unchanged(s):
    s.expect_no_mutation('poisson_rate_forecast', *([1, 4], [1000.0, 5000.0], [2000.0, 6000.0], 'messages'))

@check("Hidden check", hidden=True, category='edge', concept='ml.deviance', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('poisson_rate_forecast', *([0, 1], [10.0, 20.0], [30.0], 'trades')), {'rate': 0.03333333333333333, 'expected': [1.0], 'deviance': 0.8109302162163288, 'exposure_units': 'trades'})
