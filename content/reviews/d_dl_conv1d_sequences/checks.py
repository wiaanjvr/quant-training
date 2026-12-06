from qcheck import check, expect

@check("The dl.conv1d_sequences mechanism is correct", concept='dl.conv1d_sequences')
def mechanism(s):
    got=s.call('review_convolution', [1, 2, 3, 4], [1, -1])
    expect.equal(got['output'], [-1.0, -1.0, -1.0], what='output')

@check("A second scale preserves the dl.conv1d_sequences definition", category="numerical", concept='dl.conv1d_sequences')
def second_scale(s):
    got=s.call('review_convolution', [2, 2], [1, 1])
    expect.close(got['shared_parameters'], 2, tol=1e-8, what='shared_parameters')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.conv1d_sequences')
def edge(s):
    expect.raises(ValueError, s.fn('review_convolution'), *([], []))
