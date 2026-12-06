from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_output')
    expect.equal(got, [[1.3395230986533138, 1.3209538026933725], [0.6604769013466862, 2.6790461973066275]], what='observed_output')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_weights')
    expect.equal(got, [[0.6697615493266569, 0.3302384506733431], [0.3302384506733431, 0.6697615493266569]], what='observed_weights')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_row_sums')
    expect.equal(got, [1.0, 1.0], what='observed_row_sums')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_width')
    expect.close(got, 2, tol=1e-8, what='observed_width')
