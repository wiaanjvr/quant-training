from qcheck import check, expect

@check("Concept case 1", concept='ml.grouped_time_cv')
def case_1(s):
    s.expect_call('review_r_d_ml_grouped_time_cv', *(7, 3), returns=[[0, 2], [3, 4], [5, 6]], tol=1e-8)

@check("Concept case 2", concept='ml.grouped_time_cv')
def case_2(s):
    s.expect_call('review_r_d_ml_grouped_time_cv', *(4, 2), returns=[[0, 1], [2, 3]], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.grouped_time_cv')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_grouped_time_cv'), *(3, 1))
