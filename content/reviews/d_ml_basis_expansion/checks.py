from qcheck import check, expect

@check("Concept case 1", concept='ml.basis_expansion')
def case_1(s):
    s.expect_call('review_r_d_ml_basis_expansion', *(2.0, 3), returns=[1.0, 2.0, 4.0, 8.0], tol=1e-8)

@check("Concept case 2", concept='ml.basis_expansion')
def case_2(s):
    s.expect_call('review_r_d_ml_basis_expansion', *(0.0, 2), returns=[1.0, 0.0, 0.0], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.basis_expansion')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_basis_expansion'), *(1.0, -1))
