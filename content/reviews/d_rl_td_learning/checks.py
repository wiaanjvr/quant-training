from qcheck import check, expect

@check("The rl.td_learning mechanism is correct", concept='rl.td_learning')
def mechanism(s):
    got=s.call('review_q_update', 1, 0.2, 0.5, 0.1)
    expect.close(got['target'], 0.65, tol=1e-8, what='target')

@check("A second scale preserves the rl.td_learning definition", category="numerical", concept='rl.td_learning')
def second_scale(s):
    got=s.call('review_q_update', 1, -1, 0, 0.5, True)
    expect.close(got['updated'], 0.0, tol=1e-8, what='updated')

@check("The review rejects an unusable boundary case", category="edge", concept='rl.td_learning')
def edge(s):
    expect.raises(ValueError, s.fn('review_q_update'), *(1, 1, 1, 0))
