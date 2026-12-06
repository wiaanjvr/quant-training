from qcheck import check, expect

@check("Concept case 1", concept='ml.kernels')
def case_1(s):
    s.expect_call('review_r_d_ml_kernels', *([0.0, 0.0], [1.0, 1.0], 0.5), returns=0.36787944117144233, tol=1e-8)

@check("Concept case 2", concept='ml.kernels')
def case_2(s):
    s.expect_call('review_r_d_ml_kernels', *([1.0, 2.0], [1.0, 2.0], 2.0), returns=1.0, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.kernels')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_kernels'), *([1.0], [1.0], 0.0))
