from qcheck import check, expect

@check("The ml.portfolio_clustering mechanism is correct", concept='ml.portfolio_clustering')
def mechanism(s):
    got=s.call('review_correlation_distance', 0.5)
    expect.close(got['distance'], 1.0, tol=1e-8, what='distance')

@check("A second scale preserves the ml.portfolio_clustering definition", category="numerical", concept='ml.portfolio_clustering')
def second_scale(s):
    got=s.call('review_correlation_distance', 1)
    expect.equal(got['nearest'], True, what='nearest')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.portfolio_clustering')
def edge(s):
    expect.raises(ValueError, s.fn('review_correlation_distance'), *(1.2,))
