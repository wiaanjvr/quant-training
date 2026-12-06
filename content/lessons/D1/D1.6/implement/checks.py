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

@check("Visible implement case 1", category="correctness", concept='ml.feature_construction')
def visible_1(s):
    nested_close(s.call('construct_financial_ratios', *(8.0, 3.0, 2.0, 4.0)), {'debt_equity': 1.5, 'sales_to_market_cap': 2.0})

@check("Visible implement case 2", category="correctness", concept='ml.feature_construction')
def visible_2(s):
    nested_close(s.call('construct_financial_ratios', *(0.0, 1.0, 2.0, 5.0)), {'debt_equity': 0.5, 'sales_to_market_cap': 0.0})

@check("Invalid domain input is rejected", category="edge", concept='ml.feature_construction')
def invalid_input(s):
    expect.raises(ValueError, s.fn('construct_financial_ratios'), *(1.0, 2.0, 0.0, 4.0))

@check("The calculation is repeatable", category="quality", concept='ml.feature_construction')
def repeatable(s):
    first = s.call('construct_financial_ratios', *(8.0, 3.0, 2.0, 4.0))
    expect.equal(first, s.call('construct_financial_ratios', *(8.0, 3.0, 2.0, 4.0)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.feature_construction')
def documented(s):
    expect.true(s.has_docstring('construct_financial_ratios'), "Document the public task contract.")

@check("Hidden check", hidden=True, category='edge', concept='ml.stable_features', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('construct_financial_ratios', *(-2.0, 1.0, 2.0, 4.0)), {'debt_equity': 0.5, 'sales_to_market_cap': -0.5})
