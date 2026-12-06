from qcheck import check, expect

@check("The dl.dropout mechanism is correct", concept='dl.dropout')
def mechanism(s):
    got=s.call('review_inverted_dropout', [2, 4, 6], [1, 0, 1], 0.5)
    expect.equal(got['training'], [4.0, 0.0, 12.0], what='training')

@check("A second scale preserves the dl.dropout definition", category="numerical", concept='dl.dropout')
def second_scale(s):
    got=s.call('review_inverted_dropout', [1], [0], 1)
    expect.close(got['expected_scale'], 1.0, tol=1e-8, what='expected_scale')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.dropout')
def edge(s):
    expect.raises(ValueError, s.fn('review_inverted_dropout'), *([], [], 0.5))
