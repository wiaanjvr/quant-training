from qcheck import check, expect

@check("The dl.lstm_gru mechanism is correct", concept='dl.lstm_gru')
def mechanism(s):
    got=s.call('review_recurrent_state', [1, -1, 2], 0.5)
    expect.equal(got['states'], [1.0, -0.5, 1.75], what='states')

@check("A second scale preserves the dl.lstm_gru definition", category="numerical", concept='dl.lstm_gru')
def second_scale(s):
    got=s.call('review_recurrent_state', [2], 1)
    expect.close(got['steps'], 1, tol=1e-8, what='steps')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.lstm_gru')
def edge(s):
    expect.raises(ValueError, s.fn('review_recurrent_state'), *([], 1))
