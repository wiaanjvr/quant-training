from qcheck import check, expect

@check("Concept case 1", concept='ml.kfold')
def case_1(s):
    s.expect_call('review_r_d_ml_kfold', *(7, 3), returns=[[0, 2], [3, 4], [5, 6]], tol=1e-8)

@check("Concept case 2", concept='ml.kfold')
def case_2(s):
    s.expect_call('review_r_d_ml_kfold', *(4, 2), returns=[[0, 1], [2, 3]], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.kfold')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_kfold'), *(3, 1))
