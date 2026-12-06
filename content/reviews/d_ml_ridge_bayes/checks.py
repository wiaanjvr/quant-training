from qcheck import check, expect

@check("Concept case 1", concept='ml.ridge_bayes')
def case_1(s):
    s.expect_call('review_r_d_ml_ridge_bayes', *([[1.0], [1.0]], [1.0, 3.0], 2.0), returns=[1.0], tol=1e-8)

@check("Concept case 2", concept='ml.ridge_bayes')
def case_2(s):
    s.expect_call('review_r_d_ml_ridge_bayes', *([[1.0], [2.0]], [2.0, 4.0], 0.0), returns=[2.0], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.ridge_bayes')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_ridge_bayes'), *([[1.0]], [1.0], -1.0))
