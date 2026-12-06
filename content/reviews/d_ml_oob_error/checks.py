from qcheck import check, expect

@check("Concept case 1", concept='ml.oob_error')
def case_1(s):
    s.expect_call('review_r_d_ml_oob_error', *([0.2, 0.8], [{0}, set()], 0), returns=0.8, tol=1e-8)

@check("Concept case 2", concept='ml.oob_error')
def case_2(s):
    s.expect_call('review_r_d_ml_oob_error', *([0.3, 0.7], [{0}, {1}], 1), returns=0.3, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.oob_error')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_oob_error'), *([], [], 0))
