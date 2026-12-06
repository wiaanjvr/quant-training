from qcheck import check, expect

@check("The ml.ml_covariance mechanism is correct", concept='ml.ml_covariance')
def mechanism(s):
    got=s.call('review_inverse_variance_weights', [0.1, 0.2])
    expect.equal(got['weights'], [0.6666666666666666, 0.3333333333333333], what='weights')

@check("A second scale preserves the ml.ml_covariance definition", category="numerical", concept='ml.ml_covariance')
def second_scale(s):
    got=s.call('review_inverse_variance_weights', [1, 1])
    expect.close(got['concentration'], 0.5, tol=1e-8, what='concentration')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.ml_covariance')
def edge(s):
    expect.raises(ValueError, s.fn('review_inverse_variance_weights'), *([0, 1],))
