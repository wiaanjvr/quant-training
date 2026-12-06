from qcheck import check, expect

@check("Concept case 1", concept='ml.normal_equations')
def case_1(s):
    s.expect_call('review_r_d_ml_normal_equations', *([1.0, 2.0, 3.0], [3.0, 5.0, 7.0]), returns=[1.0, 2.0], tol=1e-8)

@check("Concept case 2", concept='ml.normal_equations')
def case_2(s):
    s.expect_call('review_r_d_ml_normal_equations', *([0.0, 1.0], [4.0, 4.0]), returns=[4.0, 0.0], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.normal_equations')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_normal_equations'), *([1.0, 1.0], [2.0, 3.0]))
