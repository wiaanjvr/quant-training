from qcheck import check, expect

@check("Concept case 1", concept='ml.deviance')
def case_1(s):
    s.expect_call('review_r_d_ml_deviance', *([0, 1, 2], [1.0, 1.0, 1.0]), returns=2.772588722239781, tol=1e-8)

@check("Concept case 2", concept='ml.deviance')
def case_2(s):
    s.expect_call('review_r_d_ml_deviance', *([1, 2], [1.0, 2.0]), returns=0.0, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.deviance')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_deviance'), *([0], [0.0]))
