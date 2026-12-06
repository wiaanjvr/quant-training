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

@check("Visible apply case 1", category="correctness", concept='ml.classification_metrics')
def visible_1(s):
    nested_close(s.call('dividend_cut_metrics', *([1, 0, 1, 0], [0.8, 0.2, 0.7, 0.4], 0.5)), {'alerts': 2, 'precision': 1.0, 'recall': 1.0, 'f1': 1.0, 'accuracy': 1.0, 'brier': 0.0825, 'mean_probability': 0.525})

@check("Visible apply case 2", category="correctness", concept='ml.classification_metrics')
def visible_2(s):
    nested_close(s.call('dividend_cut_metrics', *([1, 0], [0.2, 0.3], 0.5)), {'alerts': 0, 'precision': 0.0, 'recall': 0.0, 'f1': 0.0, 'accuracy': 0.5, 'brier': 0.365, 'mean_probability': 0.25})

@check("Invalid domain input is rejected", category="edge", concept='ml.classification_metrics')
def invalid_input(s):
    expect.raises(ValueError, s.fn('dividend_cut_metrics'), *([], [], 0.5))

@check("The calculation is repeatable", category="quality", concept='ml.classification_metrics')
def repeatable(s):
    first = s.call('dividend_cut_metrics', *([1, 0, 1, 0], [0.8, 0.2, 0.7, 0.4], 0.5))
    expect.equal(first, s.call('dividend_cut_metrics', *([1, 0, 1, 0], [0.8, 0.2, 0.7, 0.4], 0.5)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.classification_metrics')
def documented(s):
    expect.true(s.has_docstring('dividend_cut_metrics'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.classification_metrics')
def unchanged(s):
    s.expect_no_mutation('dividend_cut_metrics', *([1, 0, 1, 0], [0.8, 0.2, 0.7, 0.4], 0.5))

@check("Hidden check", hidden=True, category='edge', concept='ml.cross_entropy', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('dividend_cut_metrics', *([0, 0], [0.9, 0.8], 0.5)), {'alerts': 2, 'precision': 0.0, 'recall': 0.0, 'f1': 0.0, 'accuracy': 0.0, 'brier': 0.725, 'mean_probability': 0.85})
