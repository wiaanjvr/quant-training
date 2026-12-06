from qcheck import check, expect

@check("The dl.self_attention mechanism is correct", concept='dl.self_attention')
def mechanism(s):
    got=s.call('review_attention', [1, 0, 2], [2, 4, 6])
    expect.equal(got['weights'], [0.24472847105479764, 0.09003057317038046, 0.6652409557748218], what='weights')

@check("A second scale preserves the dl.self_attention definition", category="numerical", concept='dl.self_attention')
def second_scale(s):
    got=s.call('review_attention', [0, 0], [1, 3])
    expect.close(got['row_sum'], 1.0, tol=1e-8, what='row_sum')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.self_attention')
def edge(s):
    expect.raises(ValueError, s.fn('review_attention'), *([], []))
