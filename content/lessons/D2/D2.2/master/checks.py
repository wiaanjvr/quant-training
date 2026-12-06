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

@check("Visible master case 1", category="correctness", concept='ml.design_matrix')
def visible_1(s):
    nested_close(s.call('sector_confounding_evaluation', *([{'split': 'train', 'debt': 1.0, 'sector': 'Industrial', 'margin': 10.0}, {'split': 'train', 'debt': 2.0, 'sector': 'Industrial', 'margin': 11.0}, {'split': 'train', 'debt': 2.0, 'sector': 'Utility', 'margin': 15.0}, {'split': 'train', 'debt': 3.0, 'sector': 'Utility', 'margin': 16.0}, {'split': 'test', 'debt': 1.5, 'sector': 'Industrial', 'margin': 10.5}, {'split': 'test', 'debt': 2.5, 'sector': 'Utility', 'margin': 15.5}], 1.0)), {'crude': {'intercept': 7.0, 'debt': 3.0}, 'adjusted': {'intercept': 9.0, 'debt': 1.0, 'utility_shift': 4.0}, 'test_rmse': {'crude': 1.0, 'adjusted': 0.0}, 'rmse_improvement': 1.0, 'support': {'train_rows': 4, 'test_rows': 2}, 'finding': 'composition_confounding'})

@check("Invalid domain input is rejected", category="edge", concept='ml.design_matrix')
def invalid_input(s):
    expect.raises(ValueError, s.fn('sector_confounding_evaluation'), *([], 0.1))

@check("The calculation is repeatable", category="quality", concept='ml.design_matrix')
def repeatable(s):
    first = s.call('sector_confounding_evaluation', *([{'split': 'train', 'debt': 1.0, 'sector': 'Industrial', 'margin': 10.0}, {'split': 'train', 'debt': 2.0, 'sector': 'Industrial', 'margin': 11.0}, {'split': 'train', 'debt': 2.0, 'sector': 'Utility', 'margin': 15.0}, {'split': 'train', 'debt': 3.0, 'sector': 'Utility', 'margin': 16.0}, {'split': 'test', 'debt': 1.5, 'sector': 'Industrial', 'margin': 10.5}, {'split': 'test', 'debt': 2.5, 'sector': 'Utility', 'margin': 15.5}], 1.0))
    expect.equal(first, s.call('sector_confounding_evaluation', *([{'split': 'train', 'debt': 1.0, 'sector': 'Industrial', 'margin': 10.0}, {'split': 'train', 'debt': 2.0, 'sector': 'Industrial', 'margin': 11.0}, {'split': 'train', 'debt': 2.0, 'sector': 'Utility', 'margin': 15.0}, {'split': 'train', 'debt': 3.0, 'sector': 'Utility', 'margin': 16.0}, {'split': 'test', 'debt': 1.5, 'sector': 'Industrial', 'margin': 10.5}, {'split': 'test', 'debt': 2.5, 'sector': 'Utility', 'margin': 15.5}], 1.0)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.design_matrix')
def documented(s):
    expect.true(s.has_docstring('sector_confounding_evaluation'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.design_matrix')
def unchanged(s):
    s.expect_no_mutation('sector_confounding_evaluation', *([{'split': 'train', 'debt': 1.0, 'sector': 'Industrial', 'margin': 10.0}, {'split': 'train', 'debt': 2.0, 'sector': 'Industrial', 'margin': 11.0}, {'split': 'train', 'debt': 2.0, 'sector': 'Utility', 'margin': 15.0}, {'split': 'train', 'debt': 3.0, 'sector': 'Utility', 'margin': 16.0}, {'split': 'test', 'debt': 1.5, 'sector': 'Industrial', 'margin': 10.5}, {'split': 'test', 'debt': 2.5, 'sector': 'Utility', 'margin': 15.5}], 1.0))

@check("Hidden check", hidden=True, category='edge', concept='ml.omitted_variables', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('sector_confounding_evaluation', *([{'split': 'train', 'debt': 0.0, 'sector': 'Industrial', 'margin': 2.0}, {'split': 'train', 'debt': 1.0, 'sector': 'Industrial', 'margin': 4.0}, {'split': 'train', 'debt': 0.0, 'sector': 'Utility', 'margin': 6.0}, {'split': 'train', 'debt': 1.0, 'sector': 'Utility', 'margin': 8.0}, {'split': 'test', 'debt': 0.5, 'sector': 'Industrial', 'margin': 3.0}], 0.5)), {'crude': {'intercept': 4.0, 'debt': 2.0}, 'adjusted': {'intercept': 2.0, 'debt': 2.0, 'utility_shift': 4.0}, 'test_rmse': {'crude': 2.0, 'adjusted': 0.0}, 'rmse_improvement': 2.0, 'support': {'train_rows': 4, 'test_rows': 1}, 'finding': 'predictive_only'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.omitted_variables', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('sector_confounding_evaluation', *([{'split': 'train', 'debt': 0.0, 'sector': 'Industrial', 'margin': 2.0}, {'split': 'train', 'debt': 1.0, 'sector': 'Industrial', 'margin': 4.0}, {'split': 'train', 'debt': 0.0, 'sector': 'Utility', 'margin': 6.0}, {'split': 'train', 'debt': 1.0, 'sector': 'Utility', 'margin': 8.0}, {'split': 'test', 'debt': 0.5, 'sector': 'Industrial', 'margin': 3.0}], 0.5)), {'crude': {'intercept': 4.0, 'debt': 2.0}, 'adjusted': {'intercept': 2.0, 'debt': 2.0, 'utility_shift': 4.0}, 'test_rmse': {'crude': 2.0, 'adjusted': 0.0}, 'rmse_improvement': 2.0, 'support': {'train_rows': 4, 'test_rows': 1}, 'finding': 'predictive_only'})
