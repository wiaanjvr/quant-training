from qcheck import check, expect

@check("The ml.label_design mechanism is correct", concept='ml.label_design')
def mechanism(s):
    got=s.call('review_panel_boundary', [1, 1, 2, 3], 2)
    expect.close(got['train'], 3, tol=1e-8, what='train')

@check("A second scale preserves the ml.label_design definition", category="numerical", concept='ml.label_design')
def second_scale(s):
    got=s.call('review_panel_boundary', [1, 2, 3], 1)
    expect.equal(got['leakage'], False, what='leakage')

@check("The review rejects an unusable boundary case", category="edge", concept='ml.label_design')
def edge(s):
    expect.raises(ValueError, s.fn('review_panel_boundary'), *([], 1))
