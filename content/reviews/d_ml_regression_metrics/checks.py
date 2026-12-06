from qcheck import check, expect

@check("Concept case 1", concept='ml.regression_metrics')
def case_1(s):
    s.expect_call('review_r_d_ml_regression_metrics', *([2.0, 4.0], [2.0, 3.0]), returns=0.5, tol=1e-8)

@check("Concept case 2", concept='ml.regression_metrics')
def case_2(s):
    s.expect_call('review_r_d_ml_regression_metrics', *([1.0, 1.0], [0.0, 3.0]), returns=2.5, tol=1e-8)

@check("Concept case 3", concept='ml.regression_metrics')
def case_3(s):
    s.expect_call('review_r_d_ml_regression_metrics', *([5.0], [5.0]), returns=0.0, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.regression_metrics')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_regression_metrics'), *([], []))
