from qcheck import check, expect

@check("The rl.agent_environment mechanism is correct", concept='rl.agent_environment')
def mechanism(s):
    got=s.call('review_discounted_return', [1, 2, -1], 0.9)
    expect.close(got['total'], 1.99, tol=1e-8, what='total')

@check("A second scale preserves the rl.agent_environment definition", category="numerical", concept='rl.agent_environment')
def second_scale(s):
    got=s.call('review_discounted_return', [1, 1], 0)
    expect.close(got['horizon'], 2, tol=1e-8, what='horizon')

@check("The review rejects an unusable boundary case", category="edge", concept='rl.agent_environment')
def edge(s):
    expect.raises(ValueError, s.fn('review_discounted_return'), *([], 1))
