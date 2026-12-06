from qcheck import check, expect

@check("The ml.default_models mechanism is correct", concept='ml.default_models')
def mechanism(s):
    got=s.call('review_cost_threshold', [0.2, 0.8], [1, 0], 0.5, 10)
    expect.close(got['false_negative'], 1, tol=1e-8, what='false_negative')

@check("A second scale preserves the ml.default_models definition", category="numerical", concept='ml.default_models')
def second_scale(s):
    got=s.call('review_cost_threshold', [0.1], [0], 0.5, 5)
    expect.close(got['alerts'], 0, tol=1e-8, what='alerts')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.default_models')
def edge(s):
    expect.raises(ValueError, s.fn('review_cost_threshold'), *([], [], 0.5, 1))
