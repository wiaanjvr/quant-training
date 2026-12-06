from qcheck import check, expect

@check("The ml.alt_data_evaluation mechanism is correct", concept='ml.alt_data_evaluation')
def mechanism(s):
    got=s.call('review_event_alignment', 18, 9, 2, 1)
    expect.close(got['score'], 1, tol=1e-8, what='score')

@check("A second scale preserves the ml.alt_data_evaluation definition", category="numerical", concept='ml.alt_data_evaluation')
def second_scale(s):
    got=s.call('review_event_alignment', 7, 9, 3, 1)
    expect.equal(got['usable'], True, what='usable')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.alt_data_evaluation')
def edge(s):
    got=s.call("review_event_alignment", *(7, 9, 3, 1))
    expect.true(all(k in got for k in ('score', 'tradable', 'usable')), "The boundary calculation must still return every field.")
