from qcheck import check, expect

@check("Concept case 1", concept='ml.design_matrix')
def case_1(s):
    s.expect_call('review_r_d_ml_design_matrix', *(1.5, 'Utility', ['Industrial', 'Utility']), returns=[1.0, 1.5, 1.0], tol=1e-8)

@check("Concept case 2", concept='ml.design_matrix')
def case_2(s):
    s.expect_call('review_r_d_ml_design_matrix', *(1.5, 'Utility', ['Industrial', 'Utility'], True), returns=[1.0, 1.5, 1.0, 1.5], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.design_matrix')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_design_matrix'), *(1.0, 'Tech', ['Industrial']))
