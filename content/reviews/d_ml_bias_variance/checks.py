from qcheck import check, expect

@check("Concept case 1", concept='ml.bias_variance')
def case_1(s):
    s.expect_call('review_r_d_ml_bias_variance', *([0.2, 0.18], [0.21, 0.2]), returns='underfitting', tol=1e-8)

@check("Concept case 2", concept='ml.bias_variance')
def case_2(s):
    s.expect_call('review_r_d_ml_bias_variance', *([0.1, 0.01], [0.12, 0.09]), returns='overfitting', tol=1e-8)

@check("Concept case 3", concept='ml.bias_variance')
def case_3(s):
    s.expect_call('review_r_d_ml_bias_variance', *([0.1, 0.06], [0.11, 0.075]), returns='balanced', tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.bias_variance')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_bias_variance'), *([], []))
