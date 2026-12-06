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

@check("Visible implement case 1", category="correctness", concept='ml.target_leakage')
def visible_1(s):
    nested_close(s.call('audit_point_in_time_features', *([{'name': 'debt', 'available_on': '2024-07-15', 'source_type': 'filing'}, {'name': 'cut_notice', 'available_on': '2024-08-03', 'source_type': 'post_event'}], '2024-07-31')), {'leaked': ['cut_notice'], 'usable': ['debt']})

@check("Invalid domain input is rejected", category="edge", concept='ml.target_leakage')
def invalid_input(s):
    expect.raises(ValueError, s.fn('audit_point_in_time_features'), *([], '2024-01-01'))

@check("The calculation is repeatable", category="quality", concept='ml.target_leakage')
def repeatable(s):
    first = s.call('audit_point_in_time_features', *([{'name': 'debt', 'available_on': '2024-07-15', 'source_type': 'filing'}, {'name': 'cut_notice', 'available_on': '2024-08-03', 'source_type': 'post_event'}], '2024-07-31'))
    expect.equal(first, s.call('audit_point_in_time_features', *([{'name': 'debt', 'available_on': '2024-07-15', 'source_type': 'filing'}, {'name': 'cut_notice', 'available_on': '2024-08-03', 'source_type': 'post_event'}], '2024-07-31')), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.target_leakage')
def documented(s):
    expect.true(s.has_docstring('audit_point_in_time_features'), "Document the public task contract.")

@check("Hidden check", hidden=True, category='edge', concept='ml.temporal_leakage', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('audit_point_in_time_features', *([{'name': 'revised_sales', 'available_on': '2023-01-01', 'source_type': 'restated_history'}], '2024-01-01')), {'leaked': ['revised_sales'], 'usable': []})


@check("The task returns exactly the named evidence fields", category="quality", concept='ml.temporal_leakage')
def exact_evidence_keys(s):
    got = s.call('audit_point_in_time_features', *([{'name': 'debt', 'available_on': '2024-01-01', 'source_type': 'filing'}], '2024-12-31'))
    expect.equal(set(got), {"leaked", "usable"}, what="result keys")
