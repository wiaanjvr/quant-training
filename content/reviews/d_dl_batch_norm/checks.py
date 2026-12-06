from qcheck import check, expect

@check("The dl.batch_norm mechanism is correct", concept='dl.batch_norm')
def mechanism(s):
    got=s.call('review_normalisation', [1, 2, 3])
    expect.close(got['mean'], 2.0, tol=1e-8, what='mean')

@check("A second scale preserves the dl.batch_norm definition", category="numerical", concept='dl.batch_norm')
def second_scale(s):
    got=s.call('review_normalisation', [2, 2, 2])
    expect.close(got['scale'], 0.0031622776601683794, tol=1e-8, what='scale')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.batch_norm')
def edge(s):
    expect.raises(ValueError, s.fn('review_normalisation'), *([1],))
