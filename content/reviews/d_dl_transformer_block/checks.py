from qcheck import check, expect

@check("The dl.transformer_block mechanism is correct", concept='dl.transformer_block')
def mechanism(s):
    got=s.call('review_attention', [1, 0, 2], [2, 4, 6])
    expect.equal(got['weights'], [0.24472847105479764, 0.09003057317038046, 0.6652409557748218], what='weights')

@check("A second scale preserves the dl.transformer_block definition", category="numerical", concept='dl.transformer_block')
def second_scale(s):
    got=s.call('review_attention', [0, 0], [1, 3])
    expect.close(got['row_sum'], 1.0, tol=1e-8, what='row_sum')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.transformer_block')
def edge(s):
    expect.raises(ValueError, s.fn('review_attention'), *([], []))
