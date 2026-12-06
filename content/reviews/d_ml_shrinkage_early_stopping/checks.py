from qcheck import check, expect

@check("Concept case 1", concept='ml.shrinkage_early_stopping')
def case_1(s):
    s.expect_call('review_r_d_ml_shrinkage_early_stopping', *(0.6, 0.4, 0.1), returns=0.64, tol=1e-8)

@check("Concept case 2", concept='ml.shrinkage_early_stopping')
def case_2(s):
    s.expect_call('review_r_d_ml_shrinkage_early_stopping', *(1.0, -0.2, 0.05), returns=0.99, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.shrinkage_early_stopping')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_shrinkage_early_stopping'), *(0.5, 0.1, 0.0))
