from qcheck import check, expect

@check("The interface returns the required rows evidence", concept='ml.text_features')
def result_shape(s):
    got=s.call('sentiment_alignment', ['Profit rose', 'Loss widened'], [18, 7], [9, 9], ['profit'], ['loss'])
    for key in ('rows', 'mean_score', 'tradable_count', 'events'): expect.true(key in got, f"Missing required result {key}")

@check("The central mean_score calculation is correct for case 1", category="numerical", concept='ml.text_features')
def numerical_case_1(s):
    got=s.call('sentiment_alignment', ['Profit rose', 'Loss widened'], [18, 7], [9, 9], ['profit'], ['loss'])
    expect.close(got['mean_score'], 0.0, tol=1e-8, what='mean_score')

@check("The central tradable_count calculation is correct for case 2", category="numerical", concept='ml.text_features')
def numerical_case_2(s):
    got=s.call('sentiment_alignment', ['stable outlook'], [8], [9], ['stable'], [])
    expect.close(got['tradable_count'], 1, tol=1e-8, what='tradable_count')

@check("The diagnostic reports events consistently", category="quality", concept='ml.text_features')
def diagnostic_consistency(s):
    got=s.call('sentiment_alignment', ['Profit rose', 'Loss widened'], [18, 7], [9, 9], ['profit'], ['loss'])
    expect.close(got['events'], 2, tol=1e-8, what='events')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.text_features')
def documented(s):
    expect.true(s.has_docstring('sentiment_alignment'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.text_features')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('sentiment_alignment'), *([], [], [], [], []))

@check("Hidden check", hidden=True, category="numerical", concept='ml.text_features', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('sentiment_alignment', ['Strong growth', 'Severe loss'], [8, 16], [9, 17], ['strong', 'growth'], ['severe', 'loss'])
    expect.equal(got['rows'], [{'score': 0.6666666666666666, 'tradable': True}, {'score': -0.6666666666666666, 'tradable': True}], what='rows')

@check("Hidden check", hidden=True, category="edge", concept='ml.text_features', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('sentiment_alignment'), *(['event'], [8], [], ['good'], ['bad']))
