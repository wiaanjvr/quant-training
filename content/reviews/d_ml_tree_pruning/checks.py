from qcheck import check, expect

@check("Concept case 1", concept='ml.tree_pruning')
def case_1(s):
    s.expect_call('review_r_d_ml_tree_pruning', *([0, 0, 1, 1],), returns=0.5, tol=1e-8)

@check("Concept case 2", concept='ml.tree_pruning')
def case_2(s):
    s.expect_call('review_r_d_ml_tree_pruning', *([1, 1],), returns=0.0, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.tree_pruning')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_tree_pruning'), *([],))
