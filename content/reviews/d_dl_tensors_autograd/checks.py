from qcheck import check, expect

@check("The dl.tensors_autograd mechanism is correct", concept='dl.tensors_autograd')
def mechanism(s):
    got=s.call('review_batches', 10, 3)
    expect.equal(got['sizes'], [3, 3, 3, 1], what='sizes')

@check("A second scale preserves the dl.tensors_autograd definition", category="numerical", concept='dl.tensors_autograd')
def second_scale(s):
    got=s.call('review_batches', 0, 2)
    expect.close(got['last'], 0, tol=1e-8, what='last')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.tensors_autograd')
def edge(s):
    expect.raises(ValueError, s.fn('review_batches'), *(1, 0))
