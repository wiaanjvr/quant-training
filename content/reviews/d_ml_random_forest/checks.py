from qcheck import check, expect

@check("Concept case 1", concept='ml.random_forest')
def case_1(s):
    s.expect_call('review_r_d_ml_random_forest', *([0.2, 0.7, 0.8], 0.5), returns={'mean': 0.5666666666666667, 'class': 1}, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.random_forest')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_random_forest'), *([],))


@check("The concept calculation is repeatable", category="quality", concept='ml.random_forest')
def repeatable(s):
    expect.equal(s.call('review_r_d_ml_random_forest', *([0.2, 0.7, 0.8], 0.5)), s.call('review_r_d_ml_random_forest', *([0.2, 0.7, 0.8], 0.5)), what="repeat concept calculation")
