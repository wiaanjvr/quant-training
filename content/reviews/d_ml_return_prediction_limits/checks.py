from qcheck import check, expect

@check("The ml.return_prediction_limits mechanism is correct", concept='ml.return_prediction_limits')
def mechanism(s):
    got=s.call('review_net_spread', [2, 1, 0], [0.2, 0.1, -0.1], 0.001)
    expect.close(got['gross'], 0.30000000000000004, tol=1e-8, what='gross')

@check("A second scale preserves the ml.return_prediction_limits definition", category="numerical", concept='ml.return_prediction_limits')
def second_scale(s):
    got=s.call('review_net_spread', [1, -1], [0.1, -0.1], 0)
    expect.close(got['turnover'], 2.0, tol=1e-8, what='turnover')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.return_prediction_limits')
def edge(s):
    expect.raises(ValueError, s.fn('review_net_spread'), *([], [], 0))
