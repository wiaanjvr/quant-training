from qcheck import check, expect

@check("Concept case 1", concept='ml.generative_discriminative')
def case_1(s):
    s.expect_call('review_r_d_ml_generative_discriminative', *(0.5, [0.8], [0.2]), returns=1.3862943611198906, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.generative_discriminative')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_generative_discriminative'), *(0.0, [0.5], [0.5]))


@check("The concept calculation is repeatable", category="quality", concept='ml.generative_discriminative')
def repeatable(s):
    expect.equal(s.call('review_r_d_ml_generative_discriminative', *(0.5, [0.8], [0.2])), s.call('review_r_d_ml_generative_discriminative', *(0.5, [0.8], [0.2])), what="repeat concept calculation")
