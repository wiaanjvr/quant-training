from qcheck import check, expect

@check("Concept case 1", concept='ml.calibration')
def case_1(s):
    s.expect_call('review_r_d_ml_calibration', *(0.3, 0.31), returns=-0.01, tol=1e-8)

@check("Concept case 2", concept='ml.calibration')
def case_2(s):
    s.expect_call('review_r_d_ml_calibration', *(0.8, 0.6), returns=0.2, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.calibration')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_calibration'), *(1.2, 0.5))
