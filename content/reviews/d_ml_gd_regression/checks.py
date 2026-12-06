from qcheck import check, expect

@check("Concept case 1", concept='ml.gd_regression')
def case_1(s):
    s.expect_call('review_r_d_ml_gd_regression', *(2.0, 3.0, 0.1), returns=1.7, tol=1e-8)

@check("Concept case 2", concept='ml.gd_regression')
def case_2(s):
    s.expect_call('review_r_d_ml_gd_regression', *(1.0, -2.0, 0.05), returns=1.1, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.gd_regression')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_gd_regression'), *(1.0, 2.0, 0.0))
