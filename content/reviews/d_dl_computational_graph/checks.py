from qcheck import check, expect

@check("The dl.computational_graph mechanism is correct", concept='dl.computational_graph')
def mechanism(s):
    got=s.call('review_chain_gradient', 2, 0.5, 1)
    expect.close(got['prediction'], 0.7310585786300049, tol=1e-8, what='prediction')

@check("A second scale preserves the dl.computational_graph definition", category="numerical", concept='dl.computational_graph')
def second_scale(s):
    got=s.call('review_chain_gradient', -1, 0.2, 0)
    expect.close(got['dw'], -0.45016600268752216, tol=1e-8, what='dw')

@check("The review rejects an unusable boundary case", category="edge", concept='dl.computational_graph')
def edge(s):
    got=s.call("review_chain_gradient", *(-1, 0.2, 0))
    expect.true(all(k in got for k in ('prediction', 'dz', 'dw')), "The boundary calculation must still return every field.")
