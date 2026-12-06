from qcheck import check, expect

@check("Concept case 1", concept='ml.gbm_tuning')
def case_1(s):
    s.expect_call('review_r_d_ml_gbm_tuning', *(0.8, 0.72), returns={'selection_score': 0.8, 'honest_score': 0.72, 'gap': 0.08}, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.gbm_tuning')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_gbm_tuning'), *(1.2, 0.7))


@check("The concept calculation is repeatable", category="quality", concept='ml.gbm_tuning')
def repeatable(s):
    expect.equal(s.call('review_r_d_ml_gbm_tuning', *(0.8, 0.72)), s.call('review_r_d_ml_gbm_tuning', *(0.8, 0.72)), what="repeat concept calculation")
