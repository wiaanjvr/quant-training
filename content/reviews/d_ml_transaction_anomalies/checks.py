from qcheck import check, expect

@check("The ml.transaction_anomalies mechanism is correct", concept='ml.transaction_anomalies')
def mechanism(s):
    got=s.call('review_zscore_triage', [1, 3, 2], 1.5, 2)
    expect.equal(got['alerts'], [3.0, 2.0], what='alerts')

@check("A second scale preserves the ml.transaction_anomalies definition", category="numerical", concept='ml.transaction_anomalies')
def second_scale(s):
    got=s.call('review_zscore_triage', [0], 1, 1)
    expect.close(got['suppressed'], 1, tol=1e-8, what='suppressed')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.transaction_anomalies')
def edge(s):
    expect.raises(ValueError, s.fn('review_zscore_triage'), *([], 1, 1))
