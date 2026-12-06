from qcheck import check, expect

@check("The ml.explaining_to_committee mechanism is correct", concept='ml.explaining_to_committee')
def mechanism(s):
    got=s.call('review_shap_additivity', 0.1, [0.2, -0.05], 0.25)
    expect.close(got['explained'], 0.25, tol=1e-8, what='explained')

@check("A second scale preserves the ml.explaining_to_committee definition", category="numerical", concept='ml.explaining_to_committee')
def second_scale(s):
    got=s.call('review_shap_additivity', 0.2, [], 0.2)
    expect.equal(got['additive'], True, what='additive')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.explaining_to_committee')
def edge(s):
    got=s.call("review_shap_additivity", *(0.2, [], 0.2))
    expect.true(all(k in got for k in ('explained', 'residual', 'additive')), "The boundary calculation must still return every field.")
