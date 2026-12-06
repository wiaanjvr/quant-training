from qcheck import check, expect

@check("The interface returns the required output evidence", concept='dl.attention')
def result_shape(s):
    got=s.call('single_head_attention', [[1, 0], [0, 1]], [[1, 0], [0, 1]], [[2, 0], [0, 4]])
    for key in ('output', 'weights', 'row_sums', 'width'): expect.true(key in got, f"Missing required result {key}")

@check("The central weights calculation is correct for case 1", category="numerical", concept='dl.attention')
def numerical_case_1(s):
    got=s.call('single_head_attention', [[1, 0], [0, 1]], [[1, 0], [0, 1]], [[2, 0], [0, 4]])
    expect.equal(got['weights'], [[0.6697615493266569, 0.3302384506733431], [0.3302384506733431, 0.6697615493266569]], what='weights')

@check("The central row_sums calculation is correct for case 2", category="numerical", concept='dl.attention')
def numerical_case_2(s):
    got=s.call('single_head_attention', [[1, 1]], [[1, 0]], [[1]])
    expect.equal(got['row_sums'], [1.0], what='row_sums')

@check("The diagnostic reports width consistently", category="quality", concept='dl.attention')
def diagnostic_consistency(s):
    got=s.call('single_head_attention', [[1, 0], [0, 1]], [[1, 0], [0, 1]], [[2, 0], [0, 4]])
    expect.close(got['width'], 2, tol=1e-8, what='width')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.attention')
def documented(s):
    expect.true(s.has_docstring('single_head_attention'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.attention')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('single_head_attention'), *([], [], []))

@check("Hidden check", hidden=True, category="numerical", concept='dl.attention', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('single_head_attention', [[2, 0], [0, 1]], [[2, 0], [0, 1]], [[4, 0], [0, 2]])
    expect.equal(got['output'], [[3.7767711231713212, 0.11161443841433949], [1.3209538026933725, 1.3395230986533138]], what='output')

@check("Hidden check", hidden=True, category="edge", concept='dl.attention', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('single_head_attention'), *([[1]], [[1, 2]], [[1]]))
