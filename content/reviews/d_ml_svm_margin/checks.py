from qcheck import check, expect

@check("Concept case 1", concept='ml.svm_margin')
def case_1(s):
    s.expect_call('review_r_d_ml_svm_margin', *(2.0,), returns=1.0, tol=1e-8)

@check("Concept case 2", concept='ml.svm_margin')
def case_2(s):
    s.expect_call('review_r_d_ml_svm_margin', *(4.0,), returns=0.5, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.svm_margin')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_svm_margin'), *(0.0,))
