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

@check("Visible apply case 1", category="correctness", concept='ml.design_matrix')
def visible_1(s):
    nested_close(s.call('compare_omitted_sector_models', *([{'debt': 1.0, 'sector': 'Industrial', 'margin': 10.0}, {'debt': 2.0, 'sector': 'Industrial', 'margin': 11.0}, {'debt': 2.0, 'sector': 'Utility', 'margin': 15.0}, {'debt': 3.0, 'sector': 'Utility', 'margin': 16.0}],)), {'crude_debt': 3.0, 'adjusted_debt': 1.0, 'utility_shift': 4.0, 'crude_rmse': 1.4142135623730951, 'adjusted_rmse': 0.0, 'coefficient_change': 2.0})

@check("Invalid domain input is rejected", category="edge", concept='ml.design_matrix')
def invalid_input(s):
    expect.raises(ValueError, s.fn('compare_omitted_sector_models'), *([{'debt': 1, 'sector': 'Industrial', 'margin': 2}],))

@check("The calculation is repeatable", category="quality", concept='ml.design_matrix')
def repeatable(s):
    first = s.call('compare_omitted_sector_models', *([{'debt': 1.0, 'sector': 'Industrial', 'margin': 10.0}, {'debt': 2.0, 'sector': 'Industrial', 'margin': 11.0}, {'debt': 2.0, 'sector': 'Utility', 'margin': 15.0}, {'debt': 3.0, 'sector': 'Utility', 'margin': 16.0}],))
    expect.equal(first, s.call('compare_omitted_sector_models', *([{'debt': 1.0, 'sector': 'Industrial', 'margin': 10.0}, {'debt': 2.0, 'sector': 'Industrial', 'margin': 11.0}, {'debt': 2.0, 'sector': 'Utility', 'margin': 15.0}, {'debt': 3.0, 'sector': 'Utility', 'margin': 16.0}],)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.design_matrix')
def documented(s):
    expect.true(s.has_docstring('compare_omitted_sector_models'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.design_matrix')
def unchanged(s):
    s.expect_no_mutation('compare_omitted_sector_models', *([{'debt': 1.0, 'sector': 'Industrial', 'margin': 10.0}, {'debt': 2.0, 'sector': 'Industrial', 'margin': 11.0}, {'debt': 2.0, 'sector': 'Utility', 'margin': 15.0}, {'debt': 3.0, 'sector': 'Utility', 'margin': 16.0}],))

@check("Hidden check", hidden=True, category='edge', concept='ml.inference_vs_prediction', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('compare_omitted_sector_models', *([{'debt': 0.0, 'sector': 'Industrial', 'margin': 2.0}, {'debt': 1.0, 'sector': 'Industrial', 'margin': 4.0}, {'debt': 0.0, 'sector': 'Utility', 'margin': 6.0}, {'debt': 1.0, 'sector': 'Utility', 'margin': 8.0}],)), {'crude_debt': 2.0, 'adjusted_debt': 2.0, 'utility_shift': 4.0, 'crude_rmse': 2.0, 'adjusted_rmse': 0.0, 'coefficient_change': 0.0})
