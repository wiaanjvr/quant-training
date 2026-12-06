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

@check("Visible apply case 1", category="correctness", concept='ml.filter_wrapper_embedded')
def visible_1(s):
    nested_close(s.call('selection_frequency', *([['roe', 'debt'], ['roe', 'cash'], ['roe', 'debt']], 0.67)), {'frequencies': {'cash': 0.3333333333333333, 'debt': 0.6666666666666666, 'roe': 1.0}, 'stable': ['roe'], 'folds': 3})

@check("Invalid domain input is rejected", category="edge", concept='ml.filter_wrapper_embedded')
def invalid_input(s):
    expect.raises(ValueError, s.fn('selection_frequency'), *([], 0.5))

@check("The calculation is repeatable", category="quality", concept='ml.filter_wrapper_embedded')
def repeatable(s):
    first = s.call('selection_frequency', *([['roe', 'debt'], ['roe', 'cash'], ['roe', 'debt']], 0.67))
    expect.equal(first, s.call('selection_frequency', *([['roe', 'debt'], ['roe', 'cash'], ['roe', 'debt']], 0.67)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.filter_wrapper_embedded')
def documented(s):
    expect.true(s.has_docstring('selection_frequency'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.filter_wrapper_embedded')
def unchanged(s):
    s.expect_no_mutation('selection_frequency', *([['roe', 'debt'], ['roe', 'cash'], ['roe', 'debt']], 0.67))

@check("Hidden check", hidden=True, category='edge', concept='ml.selection_leakage', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('selection_frequency', *([['a', 'b'], ['b', 'c']], 0.5)), {'frequencies': {'a': 0.5, 'b': 1.0, 'c': 0.5}, 'stable': ['a', 'b', 'c'], 'folds': 2})
