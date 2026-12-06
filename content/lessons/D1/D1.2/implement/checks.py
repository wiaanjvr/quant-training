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

@check("Visible implement case 1", category="correctness", concept='ml.generalisation')
def visible_1(s):
    nested_close(s.call('holdout_regression_metrics', *([18.0, 21.0, 16.0], [19.0, 19.0, 17.0], [20.0, 20.0, 20.0])), {'rmse': 1.4142135623730951, 'mae': 1.3333333333333333, 'baseline_rmse': 2.6457513110645907, 'improvement': 1.2315377486914956})

@check("Visible implement case 2", category="correctness", concept='ml.generalisation')
def visible_2(s):
    nested_close(s.call('holdout_regression_metrics', *([1.0, 2.0], [1.0, 2.0], [0.0, 0.0])), {'rmse': 0.0, 'mae': 0.0, 'baseline_rmse': 1.5811388300841895, 'improvement': 1.5811388300841895})

@check("Invalid domain input is rejected", category="edge", concept='ml.generalisation')
def invalid_input(s):
    expect.raises(ValueError, s.fn('holdout_regression_metrics'), *([], [], []))

@check("The calculation is repeatable", category="quality", concept='ml.generalisation')
def repeatable(s):
    first = s.call('holdout_regression_metrics', *([18.0, 21.0, 16.0], [19.0, 19.0, 17.0], [20.0, 20.0, 20.0]))
    expect.equal(first, s.call('holdout_regression_metrics', *([18.0, 21.0, 16.0], [19.0, 19.0, 17.0], [20.0, 20.0, 20.0])), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.generalisation')
def documented(s):
    expect.true(s.has_docstring('holdout_regression_metrics'), "Document the public task contract.")

@check("Hidden check", hidden=True, category='edge', concept='ml.loss_metrics', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('holdout_regression_metrics', *([5.0], [4.0], [5.0])), {'rmse': 1.0, 'mae': 1.0, 'baseline_rmse': 0.0, 'improvement': -1.0})
