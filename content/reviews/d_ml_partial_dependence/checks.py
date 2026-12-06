from qcheck import check, expect

@check("Concept case 1", concept='ml.partial_dependence')
def case_1(s):
    s.expect_call('review_r_d_ml_partial_dependence', *([0.2, 0.4, 0.6],), returns=0.4, tol=1e-8)

@check("Concept case 2", concept='ml.partial_dependence')
def case_2(s):
    s.expect_call('review_r_d_ml_partial_dependence', *([0.8, 0.8],), returns=0.8, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.partial_dependence')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_partial_dependence'), *([],))
