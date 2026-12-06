from qcheck import check, expect

@check("The rl.exploration mechanism is correct", concept='rl.exploration')
def mechanism(s):
    got=s.call('review_epsilon_choice', [1, 3, 2], 0.1, 0.05)
    expect.close(got['exploit'], 1, tol=1e-8, what='exploit')

@check("A second scale preserves the rl.exploration definition", category="numerical", concept='rl.exploration')
def second_scale(s):
    got=s.call('review_epsilon_choice', [1, 2], 0.2, 0.8)
    expect.close(got['count'], 2, tol=1e-8, what='count')

@check("The review rejects an unusable boundary case", category="edge", concept='rl.exploration')
def edge(s):
    expect.raises(ValueError, s.fn('review_epsilon_choice'), *([], 1, 0.5))
