from qcheck import check, expect

@check('Select the strongest absolute relation.', id="e1", concept='ml.filter_wrapper_embedded')
def e1(s):
    got=s.var('top_feature')
    expect.equal(got, 'roe', what='top_feature')

@check('Retain only the requested two.', id="e2", concept='ml.selection_leakage')
def e2(s):
    got=s.var('selected_count')
    expect.equal(got, 2, what='selected_count')

@check('Run selection inside each validation fold.', id="e3", concept='ml.curse_of_dimensionality')
def e3(s):
    got=s.var('selection_inside_fold')
    expect.true(got is True, "Apply the concept to set selection_inside_fold.")
