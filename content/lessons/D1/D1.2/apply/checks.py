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

@check("Visible apply case 1", category="correctness", concept='ml.train_test_split')
def visible_1(s):
    nested_close(s.call('validate_chronological_holdout', *([{'as_of': '2024-12-31', 'actual': 18.0, 'predicted': 19.0, 'baseline': 20.0}], [{'as_of': '2025-03-31', 'actual': 21.0, 'predicted': 20.0, 'baseline': 22.0}])), {'train_end': '2024-12-31', 'test_start': '2025-03-31', 'n_train': 1, 'n_test': 1, 'rmse': 1.0, 'baseline_rmse': 1.0, 'improvement': 0.0})

@check("Invalid domain input is rejected", category="edge", concept='ml.train_test_split')
def invalid_input(s):
    expect.raises(ValueError, s.fn('validate_chronological_holdout'), *([{'as_of': '2025-01-01', 'actual': 1, 'predicted': 1, 'baseline': 1}], [{'as_of': '2024-12-31', 'actual': 1, 'predicted': 1, 'baseline': 1}]))

@check("The calculation is repeatable", category="quality", concept='ml.train_test_split')
def repeatable(s):
    first = s.call('validate_chronological_holdout', *([{'as_of': '2024-12-31', 'actual': 18.0, 'predicted': 19.0, 'baseline': 20.0}], [{'as_of': '2025-03-31', 'actual': 21.0, 'predicted': 20.0, 'baseline': 22.0}]))
    expect.equal(first, s.call('validate_chronological_holdout', *([{'as_of': '2024-12-31', 'actual': 18.0, 'predicted': 19.0, 'baseline': 20.0}], [{'as_of': '2025-03-31', 'actual': 21.0, 'predicted': 20.0, 'baseline': 22.0}])), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.train_test_split')
def documented(s):
    expect.true(s.has_docstring('validate_chronological_holdout'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.train_test_split')
def unchanged(s):
    s.expect_no_mutation('validate_chronological_holdout', *([{'as_of': '2024-12-31', 'actual': 18.0, 'predicted': 19.0, 'baseline': 20.0}], [{'as_of': '2025-03-31', 'actual': 21.0, 'predicted': 20.0, 'baseline': 22.0}]))

@check("Hidden check", hidden=True, category='edge', concept='ml.loss_metrics', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('validate_chronological_holdout', *([{'as_of': '2024-01-01', 'actual': 10, 'predicted': 11, 'baseline': 12}], [{'as_of': '2025-01-01', 'actual': 12, 'predicted': 13, 'baseline': 14}, {'as_of': '2025-04-01', 'actual': 14, 'predicted': 14, 'baseline': 16}])), {'train_end': '2024-01-01', 'test_start': '2025-01-01', 'n_train': 1, 'n_test': 2, 'rmse': 0.7071067811865476, 'baseline_rmse': 2.0, 'improvement': 1.2928932188134525})
