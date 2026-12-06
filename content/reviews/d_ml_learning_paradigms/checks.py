from qcheck import check, expect

@check("Concept case 1", concept='ml.learning_paradigms')
def case_1(s):
    s.expect_call('review_r_d_ml_learning_paradigms', *('none',), returns='unsupervised', tol=1e-8)

@check("Concept case 2", concept='ml.learning_paradigms')
def case_2(s):
    s.expect_call('review_r_d_ml_learning_paradigms', *('some',), returns='semi-supervised', tol=1e-8)

@check("Concept case 3", concept='ml.learning_paradigms')
def case_3(s):
    s.expect_call('review_r_d_ml_learning_paradigms', *('all', True), returns='reinforcement', tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.learning_paradigms')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_learning_paradigms'), *('other',))
