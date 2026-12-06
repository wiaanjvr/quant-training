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

@check("Visible apply case 1", category="correctness", concept='ml.lasso')
def visible_1(s):
    nested_close(s.call('lasso_selection_update', *({'roe': {'signal': 2.0, 'x_square': 1.0}, 'debt': {'signal': 0.3, 'x_square': 1.0}}, 0.5, 1.0)), {'coefficients': {'debt': 0.0, 'roe': 1.5}, 'selected': ['roe']})

@check("Invalid domain input is rejected", category="edge", concept='ml.lasso')
def invalid_input(s):
    expect.raises(ValueError, s.fn('lasso_selection_update'), *({}, 0.5, 1.0))

@check("The calculation is repeatable", category="quality", concept='ml.lasso')
def repeatable(s):
    first = s.call('lasso_selection_update', *({'roe': {'signal': 2.0, 'x_square': 1.0}, 'debt': {'signal': 0.3, 'x_square': 1.0}}, 0.5, 1.0))
    expect.equal(first, s.call('lasso_selection_update', *({'roe': {'signal': 2.0, 'x_square': 1.0}, 'debt': {'signal': 0.3, 'x_square': 1.0}}, 0.5, 1.0)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.lasso')
def documented(s):
    expect.true(s.has_docstring('lasso_selection_update'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.lasso')
def unchanged(s):
    s.expect_no_mutation('lasso_selection_update', *({'roe': {'signal': 2.0, 'x_square': 1.0}, 'debt': {'signal': 0.3, 'x_square': 1.0}}, 0.5, 1.0))

@check("Hidden check", hidden=True, category='edge', concept='ml.selection_stability', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('lasso_selection_update', *({'a': {'signal': 1.0, 'x_square': 1.0}, 'b': {'signal': -1.0, 'x_square': 1.0}}, 0.25, 0.5)), {'coefficients': {'a': 0.7777777777777778, 'b': -0.7777777777777778}, 'selected': ['a', 'b']})
