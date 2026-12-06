from qcheck import check, expect

@check("Concept case 1", concept='ml.stable_features')
def case_1(s):
    s.expect_call('review_r_d_ml_stable_features', *(3.0, 2.0), returns=1.5, tol=1e-8)

@check("Concept case 2", concept='ml.stable_features')
def case_2(s):
    s.expect_call('review_r_d_ml_stable_features', *(0.0, 4.0), returns=0.0, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.stable_features')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_stable_features'), *(1.0, 0.0))
