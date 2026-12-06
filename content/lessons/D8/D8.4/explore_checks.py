from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_targets')
    expect.equal(got, [2.08, -0.2], what='observed_targets')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_mean_td_error')
    expect.close(got, -0.09000000000000002, tol=1e-8, what='observed_mean_td_error')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_mean_squared_td')
    expect.close(got, 0.24820000000000006, tol=1e-8, what='observed_mean_squared_td')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_terminal_targets')
    expect.close(got, 1, tol=1e-8, what='observed_terminal_targets')
