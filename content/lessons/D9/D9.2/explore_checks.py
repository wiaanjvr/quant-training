from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_train_dates')
    expect.equal(got, ['2025-01', '2025-02'], what='observed_train_dates')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_test_dates')
    expect.equal(got, ['2025-03'], what='observed_test_dates')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_train_rows')
    expect.close(got, 3, tol=1e-8, what='observed_train_rows')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_test_rows')
    expect.close(got, 1, tol=1e-8, what='observed_test_rows')
