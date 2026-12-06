from qcheck import check, expect

@check("Concept case 1", concept='ml.elastic_net')
def case_1(s):
    s.expect_call('review_r_d_ml_elastic_net', *(2.0, 0.5), returns=1.5, tol=1e-8)

@check("Concept case 2", concept='ml.elastic_net')
def case_2(s):
    s.expect_call('review_r_d_ml_elastic_net', *(0.2, 0.5), returns=0.0, tol=1e-8)

@check("Concept case 3", concept='ml.elastic_net')
def case_3(s):
    s.expect_call('review_r_d_ml_elastic_net', *(-2.0, 0.5), returns=-1.5, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.elastic_net')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_elastic_net'), *(1.0, -1.0))
