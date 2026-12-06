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

@check("Visible implement case 1", category="correctness", concept='ml.kfold')
def visible_1(s):
    nested_close(s.call('build_expanding_folds', *(120, 4, 40)), [{'train_end': 40, 'test': [40, 59]}, {'train_end': 60, 'test': [60, 79]}, {'train_end': 80, 'test': [80, 99]}, {'train_end': 100, 'test': [100, 119]}])

@check("Visible implement case 2", category="correctness", concept='ml.kfold')
def visible_2(s):
    nested_close(s.call('build_expanding_folds', *(8, 2, 2)), [{'train_end': 2, 'test': [2, 4]}, {'train_end': 5, 'test': [5, 7]}])

@check("Invalid domain input is rejected", category="edge", concept='ml.kfold')
def invalid_input(s):
    expect.raises(ValueError, s.fn('build_expanding_folds'), *(5, 2, 5))

@check("The calculation is repeatable", category="quality", concept='ml.kfold')
def repeatable(s):
    first = s.call('build_expanding_folds', *(120, 4, 40))
    expect.equal(first, s.call('build_expanding_folds', *(120, 4, 40)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.kfold')
def documented(s):
    expect.true(s.has_docstring('build_expanding_folds'), "Document the public task contract.")

@check("Hidden check", hidden=True, category='edge', concept='ml.grouped_time_cv', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('build_expanding_folds', *(10, 3, 4)), [{'train_end': 4, 'test': [4, 5]}, {'train_end': 6, 'test': [6, 7]}, {'train_end': 8, 'test': [8, 9]}])
