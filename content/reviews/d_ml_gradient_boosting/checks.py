from qcheck import check, expect

@check("Concept case 1", concept='ml.gradient_boosting')
def case_1(s):
    s.expect_call('review_r_d_ml_gradient_boosting', *(0.6, 0.4, 0.1), returns=0.64, tol=1e-8)

@check("Concept case 2", concept='ml.gradient_boosting')
def case_2(s):
    s.expect_call('review_r_d_ml_gradient_boosting', *(1.0, -0.2, 0.05), returns=0.99, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.gradient_boosting')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_gradient_boosting'), *(0.5, 0.1, 0.0))
