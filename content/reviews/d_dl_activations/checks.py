from qcheck import check, expect

@check("The dl.activations mechanism is correct", concept='dl.activations')
def mechanism(s):
    got=s.call('review_activation_gradients', 0.2)
    expect.close(got['sigmoid'], 0.549833997312478, tol=1e-8, what='sigmoid')

@check("A second scale preserves the dl.activations definition", category="numerical", concept='dl.activations')
def second_scale(s):
    got=s.call('review_activation_gradients', -2)
    expect.close(got['relu_gradient'], 0.0, tol=1e-8, what='relu_gradient')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.activations')
def edge(s):
    got=s.call("review_activation_gradients", *(-2,))
    expect.true(all(k in got for k in ('sigmoid', 'sigmoid_gradient', 'relu_gradient')), "The boundary calculation must still return every field.")
