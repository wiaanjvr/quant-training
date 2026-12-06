from qcheck import check, expect

@check("Concept case 1", concept='ml.feature_construction')
def case_1(s):
    s.expect_call('review_r_d_ml_feature_construction', *(3.0, 2.0), returns=1.5, tol=1e-8)

@check("Concept case 2", concept='ml.feature_construction')
def case_2(s):
    s.expect_call('review_r_d_ml_feature_construction', *(0.0, 4.0), returns=0.0, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.feature_construction')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_feature_construction'), *(1.0, 0.0))
