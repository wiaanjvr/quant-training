from qcheck import check, expect

@check('Use the nearest two-feature label.', id="e1", concept='ml.knn')
def e1(s):
    got=s.var('nearest_label')
    expect.equal(got, 'quality', what='nearest_label')

@check('A unit displacement has scaled distance one on one axis.', id="e2", concept='ml.distance_metrics')
def e2(s):
    got=s.var('scaled_distance')
    expect.close(float(got), 1.0, rel=1e-5, tol=1e-5, what='scaled_distance')

@check('Use an explicit odd K for this two-class example.', id="e3", concept='ml.distance_metrics')
def e3(s):
    got=s.var('k')
    expect.equal(got, 3, what='k')
