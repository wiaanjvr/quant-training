from qcheck import check, expect

@check("Concept case 1", concept='ml.sklearn_api')
def case_1(s):
    s.expect_call('review_r_d_ml_sklearn_api', *([1, 2], [3, 4]), returns=True, tol=1e-8)

@check("Concept case 2", concept='ml.sklearn_api')
def case_2(s):
    s.expect_call('review_r_d_ml_sklearn_api', *([1, 2], [2, 3]), returns=False, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.sklearn_api')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_sklearn_api'), *([], [1]))
