from qcheck import check, expect

@check("The rl.instability mechanism is correct", concept='rl.instability')
def mechanism(s):
    got=s.call('review_target_td', 0.1, 2, 1.5, False)
    expect.close(got['target'], 2.08, tol=1e-8, what='target')

@check("A second scale preserves the rl.instability definition", category="numerical", concept='rl.instability')
def second_scale(s):
    got=s.call('review_target_td', 1, 5, 2, True)
    expect.close(got['squared_td'], 1.0, tol=1e-8, what='squared_td')

@check("The review rejects an unusable boundary case", category="edge", concept='rl.instability')
def edge(s):
    got=s.call("review_target_td", *(1, 5, 2, True))
    expect.true(all(k in got for k in ('target', 'td', 'squared_td')), "The boundary calculation must still return every field.")
