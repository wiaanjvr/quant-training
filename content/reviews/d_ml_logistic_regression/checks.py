from qcheck import check, expect

@check("Concept case 1", concept='ml.logistic_regression')
def case_1(s):
    s.expect_call('review_r_d_ml_logistic_regression', *(0.0,), returns=0.5, tol=1e-8)

@check("Concept case 2", concept='ml.logistic_regression')
def case_2(s):
    s.expect_call('review_r_d_ml_logistic_regression', *(1.0,), returns=0.7310585786300049, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.logistic_regression')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_logistic_regression'), *('bad',))
