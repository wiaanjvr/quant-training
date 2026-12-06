from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_rows')
    expect.equal(got, [{'score': 0.3333333333333333, 'tradable': False}, {'score': -0.3333333333333333, 'tradable': True}], what='observed_rows')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_mean_score')
    expect.close(got, 0.0, tol=1e-8, what='observed_mean_score')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_tradable_count')
    expect.close(got, 1, tol=1e-8, what='observed_tradable_count')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_events')
    expect.close(got, 2, tol=1e-8, what='observed_events')
