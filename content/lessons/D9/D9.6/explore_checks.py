from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_alerts')
    expect.equal(got, [{'row': 2, 'score': 3.2, 'category': 'identity'}, {'row': 1, 'score': 2.1, 'category': 'cash'}], what='observed_alerts')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_alert_count')
    expect.close(got, 2, tol=1e-8, what='observed_alert_count')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_suppressed')
    expect.close(got, 1, tol=1e-8, what='observed_suppressed')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_top_score')
    expect.close(got, 3.2, tol=1e-8, what='observed_top_score')
