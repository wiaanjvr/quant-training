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

@check("Visible master case 1", category="correctness", concept='ml.feature_scaling')
def visible_1(s):
    nested_close(s.call('build_point_in_time_features', *([{'company': 'A', 'available_on': '2024-01-01', 'sales': 8, 'debt': 2, 'equity': 2, 'market_cap': 4, 'roe': 0.1}, {'company': 'B', 'available_on': '2024-01-01', 'sales': 10, 'debt': 4, 'equity': 4, 'market_cap': 5, 'roe': 0.14}], [{'company': 'C', 'available_on': '2024-12-01', 'sales': 9, 'debt': 3, 'equity': 3, 'market_cap': 6, 'roe': 0.16}, {'company': 'D', 'available_on': '2025-02-01', 'sales': 9, 'debt': 3, 'equity': 3, 'market_cap': 6, 'roe': 0.16}], '2024-12-31')), {'decision_date': '2024-12-31', 'scaler': {'mean': 0.12, 'std': 0.02}, 'features': [{'company': 'C', 'debt_equity': 1.0, 'sales_to_market_cap': 1.5, 'roe_z': 2.0}], 'rejected': ['D']})

@check("Invalid domain input is rejected", category="edge", concept='ml.feature_scaling')
def invalid_input(s):
    expect.raises(ValueError, s.fn('build_point_in_time_features'), *([], [], '2024-12-31'))

@check("The calculation is repeatable", category="quality", concept='ml.feature_scaling')
def repeatable(s):
    first = s.call('build_point_in_time_features', *([{'company': 'A', 'available_on': '2024-01-01', 'sales': 8, 'debt': 2, 'equity': 2, 'market_cap': 4, 'roe': 0.1}, {'company': 'B', 'available_on': '2024-01-01', 'sales': 10, 'debt': 4, 'equity': 4, 'market_cap': 5, 'roe': 0.14}], [{'company': 'C', 'available_on': '2024-12-01', 'sales': 9, 'debt': 3, 'equity': 3, 'market_cap': 6, 'roe': 0.16}, {'company': 'D', 'available_on': '2025-02-01', 'sales': 9, 'debt': 3, 'equity': 3, 'market_cap': 6, 'roe': 0.16}], '2024-12-31'))
    expect.equal(first, s.call('build_point_in_time_features', *([{'company': 'A', 'available_on': '2024-01-01', 'sales': 8, 'debt': 2, 'equity': 2, 'market_cap': 4, 'roe': 0.1}, {'company': 'B', 'available_on': '2024-01-01', 'sales': 10, 'debt': 4, 'equity': 4, 'market_cap': 5, 'roe': 0.14}], [{'company': 'C', 'available_on': '2024-12-01', 'sales': 9, 'debt': 3, 'equity': 3, 'market_cap': 6, 'roe': 0.16}, {'company': 'D', 'available_on': '2025-02-01', 'sales': 9, 'debt': 3, 'equity': 3, 'market_cap': 6, 'roe': 0.16}], '2024-12-31')), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.feature_scaling')
def documented(s):
    expect.true(s.has_docstring('build_point_in_time_features'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.feature_scaling')
def unchanged(s):
    s.expect_no_mutation('build_point_in_time_features', *([{'company': 'A', 'available_on': '2024-01-01', 'sales': 8, 'debt': 2, 'equity': 2, 'market_cap': 4, 'roe': 0.1}, {'company': 'B', 'available_on': '2024-01-01', 'sales': 10, 'debt': 4, 'equity': 4, 'market_cap': 5, 'roe': 0.14}], [{'company': 'C', 'available_on': '2024-12-01', 'sales': 9, 'debt': 3, 'equity': 3, 'market_cap': 6, 'roe': 0.16}, {'company': 'D', 'available_on': '2025-02-01', 'sales': 9, 'debt': 3, 'equity': 3, 'market_cap': 6, 'roe': 0.16}], '2024-12-31'))

@check("Hidden check", hidden=True, category='edge', concept='ml.stable_features', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('build_point_in_time_features', *([{'company': 'A', 'available_on': '2024-01-01', 'sales': 8, 'debt': 2, 'equity': 2, 'market_cap': 4, 'roe': 0.1}, {'company': 'B', 'available_on': '2024-01-01', 'sales': 10, 'debt': 4, 'equity': 4, 'market_cap': 5, 'roe': 0.14}], [{'company': 'E', 'available_on': '2024-06-01', 'sales': 2, 'debt': 1, 'equity': 0, 'market_cap': 1, 'roe': 0.12}], '2024-12-31')), {'decision_date': '2024-12-31', 'scaler': {'mean': 0.12, 'std': 0.02}, 'features': [], 'rejected': ['E']})

@check("Hidden check", hidden=True, category="numerical", concept='ml.stable_features', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('build_point_in_time_features', *([{'company': 'A', 'available_on': '2024-01-01', 'sales': 8, 'debt': 2, 'equity': 2, 'market_cap': 4, 'roe': 0.1}, {'company': 'B', 'available_on': '2024-01-01', 'sales': 10, 'debt': 4, 'equity': 4, 'market_cap': 5, 'roe': 0.14}], [{'company': 'E', 'available_on': '2024-06-01', 'sales': 2, 'debt': 1, 'equity': 0, 'market_cap': 1, 'roe': 0.12}], '2024-12-31')), {'decision_date': '2024-12-31', 'scaler': {'mean': 0.12, 'std': 0.02}, 'features': [], 'rejected': ['E']})
