from qcheck import check, expect

@check("Concept case 1", concept='ml.interpretability_limits')
def case_1(s):
    s.expect_call('review_r_d_ml_interpretability_limits', *(0.35, [0.41, 0.43]), returns=0.07, tol=1e-8)

@check("Concept case 2", concept='ml.interpretability_limits')
def case_2(s):
    s.expect_call('review_r_d_ml_interpretability_limits', *(0.2, [0.19, 0.21]), returns=0.0, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.interpretability_limits')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_interpretability_limits'), *(0.2, []))
