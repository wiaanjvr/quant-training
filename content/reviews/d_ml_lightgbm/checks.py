from qcheck import check, expect

@check("Concept case 1", concept='ml.lightgbm')
def case_1(s):
    s.expect_call('review_r_d_ml_lightgbm', *(2.0, 2.0, 1.0, 1.0, 0.0, 0.0), returns=0.0, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.lightgbm')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_lightgbm'), *(1.0, 0.0, 1.0, 0.0, 0.0, 0.0))


@check("The concept calculation is repeatable", category="quality", concept='ml.lightgbm')
def repeatable(s):
    expect.equal(s.call('review_r_d_ml_lightgbm', *(2.0, 2.0, 1.0, 1.0, 0.0, 0.0)), s.call('review_r_d_ml_lightgbm', *(2.0, 2.0, 1.0, 1.0, 0.0, 0.0)), what="repeat concept calculation")
