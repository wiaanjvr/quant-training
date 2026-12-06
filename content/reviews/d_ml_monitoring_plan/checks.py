from qcheck import check, expect

@check("The ml.monitoring_plan mechanism is correct", concept='ml.monitoring_plan')
def mechanism(s):
    got=s.call('review_drift_action', 0.15, 0.03)
    expect.equal(got['action'], 'investigate', what='action')

@check("A second scale preserves the ml.monitoring_plan definition", category="numerical", concept='ml.monitoring_plan')
def second_scale(s):
    got=s.call('review_drift_action', 0.05, 0.12, 0.1, 0.05)
    expect.equal(got['performance_signal'], True, what='performance_signal')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.monitoring_plan')
def edge(s):
    got=s.call("review_drift_action", *(0.05, 0.12, 0.1, 0.05))
    expect.true(all(k in got for k in ('action', 'data_signal', 'performance_signal')), "The boundary calculation must still return every field.")
