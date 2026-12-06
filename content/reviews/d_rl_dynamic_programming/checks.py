from qcheck import check, expect

@check("The rl.dynamic_programming mechanism is correct", concept='rl.dynamic_programming')
def mechanism(s):
    got=s.call('review_bellman', 0.2, 0.5, 0.9)
    expect.close(got['backup'], 0.65, tol=1e-8, what='backup')

@check("A second scale preserves the rl.dynamic_programming definition", category="numerical", concept='rl.dynamic_programming')
def second_scale(s):
    got=s.call('review_bellman', 1, 0, 1)
    expect.close(got['immediate'], 1.0, tol=1e-8, what='immediate')

@check("The review rejects an unusable boundary case", category="edge", concept='rl.dynamic_programming')
def edge(s):
    expect.raises(ValueError, s.fn('review_bellman'), *(1, 1, 2))
