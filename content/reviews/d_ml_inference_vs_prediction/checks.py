from qcheck import check, expect

@check("Concept case 1", concept='ml.inference_vs_prediction')
def case_1(s):
    s.expect_call('review_r_d_ml_inference_vs_prediction', *([0.6, 0.7, 0.8],), returns={'mean': 0.7, 'se': 0.057735026919}, tol=1e-8)

@check("Concept case 2", concept='ml.inference_vs_prediction')
def case_2(s):
    s.expect_call('review_r_d_ml_inference_vs_prediction', *([0.5, 0.5],), returns={'mean': 0.5, 'se': 0.0}, tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.inference_vs_prediction')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_inference_vs_prediction'), *([0.7],))
