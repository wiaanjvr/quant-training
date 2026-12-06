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

@check("Visible apply case 1", category="correctness", concept='ml.preprocessing_leakage')
def visible_1(s):
    nested_close(s.call('impute_inside_training_fold', *([1.0, None, 5.0], [None, 9.0])), {'median': 3.0, 'imputed_training': [1.0, 3.0, 5.0], 'imputed_validation': [3.0, 9.0]})

@check("Visible apply case 2", category="correctness", concept='ml.preprocessing_leakage')
def visible_2(s):
    nested_close(s.call('impute_inside_training_fold', *([2.0, 4.0, 6.0, 8.0], [None])), {'median': 5.0, 'imputed_training': [2.0, 4.0, 6.0, 8.0], 'imputed_validation': [5.0]})

@check("Invalid domain input is rejected", category="edge", concept='ml.preprocessing_leakage')
def invalid_input(s):
    expect.raises(ValueError, s.fn('impute_inside_training_fold'), *([None], [1.0]))

@check("The calculation is repeatable", category="quality", concept='ml.preprocessing_leakage')
def repeatable(s):
    first = s.call('impute_inside_training_fold', *([1.0, None, 5.0], [None, 9.0]))
    expect.equal(first, s.call('impute_inside_training_fold', *([1.0, None, 5.0], [None, 9.0])), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.preprocessing_leakage')
def documented(s):
    expect.true(s.has_docstring('impute_inside_training_fold'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.preprocessing_leakage')
def unchanged(s):
    s.expect_no_mutation('impute_inside_training_fold', *([1.0, None, 5.0], [None, 9.0]))

@check("Hidden check", hidden=True, category='edge', concept='ml.pipelines', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('impute_inside_training_fold', *([10.0, None, 20.0], [None, 30.0])), {'median': 15.0, 'imputed_training': [10.0, 15.0, 20.0], 'imputed_validation': [15.0, 30.0]})
