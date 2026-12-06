from qcheck import check, expect

@check("The dl.mlp mechanism is correct", concept='dl.mlp')
def mechanism(s):
    got=s.call('review_affine_neuron', [0.5, -1], [0.8, 0.2], 0.1)
    expect.close(got['logit'], 0.30000000000000004, tol=1e-8, what='logit')

@check("A second scale preserves the dl.mlp definition", category="numerical", concept='dl.mlp')
def second_scale(s):
    got=s.call('review_affine_neuron', [1, 2], [-1, -1], 3)
    expect.close(got['prediction'], 1, tol=1e-8, what='prediction')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.mlp')
def edge(s):
    expect.raises(ValueError, s.fn('review_affine_neuron'), *([], [], 0))
