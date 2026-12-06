from qcheck import check, expect

@check("The ml.regime_aware_models mechanism is correct", concept='ml.regime_aware_models')
def mechanism(s):
    got=s.call('review_inverse_error_blend', [0.2, 0.1], [0.3, 0.2])
    expect.equal(got['weights'], [0.3333333333344445, 0.6666666666655555], what='weights')

@check("A second scale preserves the ml.regime_aware_models definition", category="numerical", concept='ml.regime_aware_models')
def second_scale(s):
    got=s.call('review_inverse_error_blend', [0, 0.1], [0.2, 0.3])
    expect.close(got['models'], 2, tol=1e-8, what='models')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.regime_aware_models')
def edge(s):
    expect.raises(ValueError, s.fn('review_inverse_error_blend'), *([], []))
