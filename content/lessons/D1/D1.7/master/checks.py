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

@check("Visible master case 1", category="correctness", concept='ml.filter_wrapper_embedded')
def visible_1(s):
    nested_close(s.call('nested_feature_selection_review', *([{'selected': ['roe', 'debt'], 'inner_scores': [0.7, 0.71], 'outer_score': 0.73, 'baseline_outer': 0.7, 'selection_scope': 'outer_train'}, {'selected': ['roe', 'cash'], 'inner_scores': [0.68, 0.7], 'outer_score': 0.72, 'baseline_outer': 0.7, 'selection_scope': 'outer_train'}], 0.75, 0.01)), {'selected_by_fold': [['roe', 'debt'], ['roe', 'cash']], 'selection_frequency': {'cash': 0.5, 'debt': 0.5, 'roe': 1.0}, 'stable_features': ['roe'], 'outer_improvement': [0.03, 0.02], 'mean_improvement': 0.025, 'leaky_fold_count': 0, 'decision': 'research_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.filter_wrapper_embedded')
def invalid_input(s):
    expect.raises(ValueError, s.fn('nested_feature_selection_review'), *([], 0.5, 0.01))

@check("The calculation is repeatable", category="quality", concept='ml.filter_wrapper_embedded')
def repeatable(s):
    first = s.call('nested_feature_selection_review', *([{'selected': ['roe', 'debt'], 'inner_scores': [0.7, 0.71], 'outer_score': 0.73, 'baseline_outer': 0.7, 'selection_scope': 'outer_train'}, {'selected': ['roe', 'cash'], 'inner_scores': [0.68, 0.7], 'outer_score': 0.72, 'baseline_outer': 0.7, 'selection_scope': 'outer_train'}], 0.75, 0.01))
    expect.equal(first, s.call('nested_feature_selection_review', *([{'selected': ['roe', 'debt'], 'inner_scores': [0.7, 0.71], 'outer_score': 0.73, 'baseline_outer': 0.7, 'selection_scope': 'outer_train'}, {'selected': ['roe', 'cash'], 'inner_scores': [0.68, 0.7], 'outer_score': 0.72, 'baseline_outer': 0.7, 'selection_scope': 'outer_train'}], 0.75, 0.01)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.filter_wrapper_embedded')
def documented(s):
    expect.true(s.has_docstring('nested_feature_selection_review'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.filter_wrapper_embedded')
def unchanged(s):
    s.expect_no_mutation('nested_feature_selection_review', *([{'selected': ['roe', 'debt'], 'inner_scores': [0.7, 0.71], 'outer_score': 0.73, 'baseline_outer': 0.7, 'selection_scope': 'outer_train'}, {'selected': ['roe', 'cash'], 'inner_scores': [0.68, 0.7], 'outer_score': 0.72, 'baseline_outer': 0.7, 'selection_scope': 'outer_train'}], 0.75, 0.01))

@check("Hidden check", hidden=True, category='edge', concept='ml.curse_of_dimensionality', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('nested_feature_selection_review', *([{'selected': ['roe'], 'inner_scores': [0.8], 'outer_score': 0.82, 'baseline_outer': 0.7, 'selection_scope': 'all_data'}], 1.0, 0.01)), {'selected_by_fold': [['roe']], 'selection_frequency': {'roe': 1.0}, 'stable_features': ['roe'], 'outer_improvement': [0.12], 'mean_improvement': 0.12, 'leaky_fold_count': 1, 'decision': 'baseline'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.curse_of_dimensionality', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('nested_feature_selection_review', *([{'selected': ['roe'], 'inner_scores': [0.8], 'outer_score': 0.82, 'baseline_outer': 0.7, 'selection_scope': 'all_data'}], 1.0, 0.01)), {'selected_by_fold': [['roe']], 'selection_frequency': {'roe': 1.0}, 'stable_features': ['roe'], 'outer_improvement': [0.12], 'mean_improvement': 0.12, 'leaky_fold_count': 1, 'decision': 'baseline'})
