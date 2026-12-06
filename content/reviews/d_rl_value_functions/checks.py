from qcheck import check, expect

@check("The rl.value_functions mechanism is correct", concept='rl.value_functions')
def mechanism(s):
    got=s.call('review_bellman', 0.2, 0.5, 0.9)
    expect.close(got['backup'], 0.65, tol=1e-8, what='backup')

@check("A second scale preserves the rl.value_functions definition", category="numerical", concept='rl.value_functions')
def second_scale(s):
    got=s.call('review_bellman', 1, 0, 1)
    expect.close(got['immediate'], 1.0, tol=1e-8, what='immediate')

@check("The review rejects an unusable boundary case", category="edge", concept='rl.value_functions')
def edge(s):
    expect.raises(ValueError, s.fn('review_bellman'), *(1, 1, 2))
