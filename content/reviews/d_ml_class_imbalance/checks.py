from qcheck import check, expect

@check("Concept case 1", concept='ml.class_imbalance')
def case_1(s):
    s.expect_call('review_r_d_ml_class_imbalance', *(8, 2, 2), returns=0.8, tol=1e-8)

@check("Concept case 2", concept='ml.class_imbalance')
def case_2(s):
    s.expect_call('review_r_d_ml_class_imbalance', *(0, 5, 3), returns=0.0, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.class_imbalance')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_class_imbalance'), *(0, 0, 0))
