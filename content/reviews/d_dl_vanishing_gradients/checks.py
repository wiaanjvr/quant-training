from qcheck import check, expect

@check("The dl.vanishing_gradients mechanism is correct", concept='dl.vanishing_gradients')
def mechanism(s):
    got=s.call('review_learning_rate_step', 1, 0.2, 0.1, 0)
    expect.close(got['sgd'], 0.98, tol=1e-8, what='sgd')

@check("A second scale preserves the dl.vanishing_gradients definition", category="numerical", concept='dl.vanishing_gradients')
def second_scale(s):
    got=s.call('review_learning_rate_step', 2, -0.5, 0.01, 0.9)
    expect.close(got['gradient_norm'], 0.5, tol=1e-8, what='gradient_norm')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.vanishing_gradients')
def edge(s):
    expect.raises(ValueError, s.fn('review_learning_rate_step'), *(1, 1, 0))
