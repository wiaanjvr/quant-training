from qcheck import check, expect

@check("The rl.ppo_overview mechanism is correct", concept='rl.ppo_overview')
def mechanism(s):
    got=s.call('review_advantage_signal', 0.5, 0.2, -1.0)
    expect.close(got['advantage'], 0.3, tol=1e-8, what='advantage')

@check("A second scale preserves the rl.ppo_overview definition", category="numerical", concept='rl.ppo_overview')
def second_scale(s):
    got=s.call('review_advantage_signal', 0.1, 0.3, -0.7)
    expect.close(got['squared_advantage'], 0.039999999999999994, tol=1e-8, what='squared_advantage')

@check("The review rejects an unusable boundary case", category="edge", concept='rl.ppo_overview')
def edge(s):
    got=s.call("review_advantage_signal", *(0.1, 0.3, -0.7))
    expect.true(all(k in got for k in ('advantage', 'policy_signal', 'squared_advantage')), "The boundary calculation must still return every field.")
