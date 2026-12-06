from qcheck import check, expect

@check("Concept case 1", concept='ml.grid_random_search')
def case_1(s):
    s.expect_call('review_r_d_ml_grid_random_search', *(0.74, 0.7), returns=0.04, tol=1e-8)

@check("Concept case 2", concept='ml.grid_random_search')
def case_2(s):
    s.expect_call('review_r_d_ml_grid_random_search', *(0.7, 0.7), returns=0.0, tol=1e-8)

@check("Concept case 3", concept='ml.grid_random_search')
def case_3(s):
    s.expect_call('review_r_d_ml_grid_random_search', *(0.68, 0.72), returns=-0.04, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.grid_random_search')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_grid_random_search'), *(-1.0, 0.7))
