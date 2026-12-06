from qcheck import check, expect

@check("The dl.universal_approximation mechanism is correct", concept='dl.universal_approximation')
def mechanism(s):
    got=s.call('review_learning_rate_step', 1, 0.2, 0.1, 0)
    expect.close(got['sgd'], 0.98, tol=1e-8, what='sgd')

@check("A second scale preserves the dl.universal_approximation definition", category="numerical", concept='dl.universal_approximation')
def second_scale(s):
    got=s.call('review_learning_rate_step', 2, -0.5, 0.01, 0.9)
    expect.close(got['gradient_norm'], 0.5, tol=1e-8, what='gradient_norm')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.universal_approximation')
def edge(s):
    expect.raises(ValueError, s.fn('review_learning_rate_step'), *(1, 1, 0))
