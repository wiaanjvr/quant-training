from qcheck import check, expect

@check("The ml.discovery_haircut mechanism is correct", concept='ml.discovery_haircut')
def mechanism(s):
    got=s.call('review_multiple_testing', 100, [0.01, 0.0001, 0.2])
    expect.close(got['expected_false'], 5.0, tol=1e-8, what='expected_false')

@check("A second scale preserves the ml.discovery_haircut definition", category="numerical", concept='ml.discovery_haircut')
def second_scale(s):
    got=s.call('review_multiple_testing', 10, [0.01, 0.05])
    expect.close(got['bonferroni'], 0, tol=1e-8, what='bonferroni')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.discovery_haircut')
def edge(s):
    expect.raises(ValueError, s.fn('review_multiple_testing'), *(0, [0.1]))
