from qcheck import check, expect

@check("Concept case 1", concept='ml.cross_entropy')
def case_1(s):
    s.expect_call('review_r_d_ml_cross_entropy', *(1, 0.8), returns=0.2231435513142097, tol=1e-8)

@check("Concept case 2", concept='ml.cross_entropy')
def case_2(s):
    s.expect_call('review_r_d_ml_cross_entropy', *(0, 0.2), returns=0.2231435513142097, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.cross_entropy')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_cross_entropy'), *(2, 0.5))
