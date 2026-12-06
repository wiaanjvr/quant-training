from qcheck import check, expect

@check("Concept case 1", concept='ml.tree_splitting')
def case_1(s):
    s.expect_call('review_r_d_ml_tree_splitting', *([0, 0, 1], [1, 1]), returns=0.2133333333333333, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.tree_splitting')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_tree_splitting'), *([], [1]))


@check("The concept calculation is repeatable", category="quality", concept='ml.tree_splitting')
def repeatable(s):
    expect.equal(s.call('review_r_d_ml_tree_splitting', *([0, 0, 1], [1, 1])), s.call('review_r_d_ml_tree_splitting', *([0, 0, 1], [1, 1])), what="repeat concept calculation")
