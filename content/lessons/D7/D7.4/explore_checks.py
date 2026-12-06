from qcheck import check, expect

@check("Explore experiment e1")

def e1(s):
    got = s.var('observed_initial_loss')
    expect.close(got, 1.2025001049041748, tol=1e-8, what='observed_initial_loss')
@check("Explore experiment e2")

def e2(s):
    got = s.var('observed_weights')
    expect.equal(got, [0.3450000286102295, 0.24500000476837158], what='observed_weights')
@check("Explore experiment e3")

def e3(s):
    got = s.var('observed_bias')
    expect.close(got, 0.25, tol=1e-8, what='observed_bias')
@check("Explore experiment e4")

def e4(s):
    got = s.var('observed_predictions')
    expect.equal(got, [1.0850000381469727, 0.4950000047683716], what='observed_predictions')
