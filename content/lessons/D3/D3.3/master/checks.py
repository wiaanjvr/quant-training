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

@check("Visible master case 1", category="correctness", concept='ml.tree_splitting')
def visible_1(s):
    nested_close(s.call('select_pruned_tree_rule', *([{'depth': 2, 'min_leaf': 10, 'validation_losses': [0.2, 0.18], 'tree_root': 'payout_cover', 'leaf_sizes': [30, 20]}, {'depth': 5, 'min_leaf': 5, 'validation_losses': [0.185, 0.18], 'tree_root': 'debt', 'leaf_sizes': [10, 8, 7]}], 5, 0.22, 0.02)), {'chosen': {'depth': 2, 'min_leaf': 10, 'mean_loss': 0.19, 'tree_root': 'payout_cover', 'leaf_sizes': [30, 20]}, 'mean_loss': 0.19, 'path': [{'depth': 2, 'min_leaf': 10, 'mean_loss': 0.19, 'tree_root': 'payout_cover', 'leaf_sizes': [30, 20]}, {'depth': 5, 'min_leaf': 5, 'mean_loss': 0.1825, 'tree_root': 'debt', 'leaf_sizes': [10, 8, 7]}], 'decision': 'review_candidate'})

@check("Invalid domain input is rejected", category="edge", concept='ml.tree_splitting')
def invalid_input(s):
    expect.raises(ValueError, s.fn('select_pruned_tree_rule'), *([], 5, 0.2, 0.01))

@check("The calculation is repeatable", category="quality", concept='ml.tree_splitting')
def repeatable(s):
    first = s.call('select_pruned_tree_rule', *([{'depth': 2, 'min_leaf': 10, 'validation_losses': [0.2, 0.18], 'tree_root': 'payout_cover', 'leaf_sizes': [30, 20]}, {'depth': 5, 'min_leaf': 5, 'validation_losses': [0.185, 0.18], 'tree_root': 'debt', 'leaf_sizes': [10, 8, 7]}], 5, 0.22, 0.02))
    expect.equal(first, s.call('select_pruned_tree_rule', *([{'depth': 2, 'min_leaf': 10, 'validation_losses': [0.2, 0.18], 'tree_root': 'payout_cover', 'leaf_sizes': [30, 20]}, {'depth': 5, 'min_leaf': 5, 'validation_losses': [0.185, 0.18], 'tree_root': 'debt', 'leaf_sizes': [10, 8, 7]}], 5, 0.22, 0.02)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.tree_splitting')
def documented(s):
    expect.true(s.has_docstring('select_pruned_tree_rule'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.tree_splitting')
def unchanged(s):
    s.expect_no_mutation('select_pruned_tree_rule', *([{'depth': 2, 'min_leaf': 10, 'validation_losses': [0.2, 0.18], 'tree_root': 'payout_cover', 'leaf_sizes': [30, 20]}, {'depth': 5, 'min_leaf': 5, 'validation_losses': [0.185, 0.18], 'tree_root': 'debt', 'leaf_sizes': [10, 8, 7]}], 5, 0.22, 0.02))

@check("Hidden check", hidden=True, category='edge', concept='ml.tree_pruning', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('select_pruned_tree_rule', *([{'depth': 1, 'min_leaf': 10, 'validation_losses': [0.3], 'tree_root': 'roe', 'leaf_sizes': [20, 30]}], 10, 0.25, 0.0)), {'chosen': {'depth': 1, 'min_leaf': 10, 'mean_loss': 0.3, 'tree_root': 'roe', 'leaf_sizes': [20, 30]}, 'mean_loss': 0.3, 'path': [{'depth': 1, 'min_leaf': 10, 'mean_loss': 0.3, 'tree_root': 'roe', 'leaf_sizes': [20, 30]}], 'decision': 'baseline'})

@check("Hidden check", hidden=True, category="numerical", concept='ml.tree_pruning', feedback="A second hidden case checks that the method is valid beyond the first example and still respects the task contract.")
def hidden_second(s):
    nested_close(s.call('select_pruned_tree_rule', *([{'depth': 1, 'min_leaf': 10, 'validation_losses': [0.3], 'tree_root': 'roe', 'leaf_sizes': [20, 30]}], 10, 0.25, 0.0)), {'chosen': {'depth': 1, 'min_leaf': 10, 'mean_loss': 0.3, 'tree_root': 'roe', 'leaf_sizes': [20, 30]}, 'mean_loss': 0.3, 'path': [{'depth': 1, 'min_leaf': 10, 'mean_loss': 0.3, 'tree_root': 'roe', 'leaf_sizes': [20, 30]}], 'decision': 'baseline'})
