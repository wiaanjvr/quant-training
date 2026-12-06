from qcheck import check, expect

@check('Count fields known by the decision date.', id="e1", concept='ml.target_leakage')
def e1(s):
    got=s.var('safe_field_count')
    expect.equal(got, 2, what='safe_field_count')

@check('Count fields published later.', id="e2", concept='ml.preprocessing_leakage')
def e2(s):
    got=s.var('leaked_field_count')
    expect.equal(got, 1, what='leaked_field_count')

@check('Record the controlling as-of date.', id="e3", concept='ml.temporal_leakage')
def e3(s):
    got=s.var('usable_as_of')
    expect.equal(got, '2024-07-31', what='usable_as_of')
