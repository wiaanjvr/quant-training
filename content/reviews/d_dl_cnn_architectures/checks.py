from qcheck import check, expect

@check("The dl.cnn_architectures mechanism is correct", concept='dl.cnn_architectures')
def mechanism(s):
    got=s.call('review_convolution', [1, 2, 3, 4], [1, -1])
    expect.equal(got['output'], [-1.0, -1.0, -1.0], what='output')

@check("A second scale preserves the dl.cnn_architectures definition", category="numerical", concept='dl.cnn_architectures')
def second_scale(s):
    got=s.call('review_convolution', [2, 2], [1, 1])
    expect.close(got['shared_parameters'], 2, tol=1e-8, what='shared_parameters')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.cnn_architectures')
def edge(s):
    expect.raises(ValueError, s.fn('review_convolution'), *([], []))
