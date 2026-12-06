from qcheck import check, expect

@check("The interface returns the required output evidence", concept='dl.convolution')
def result_shape(s):
    got=s.call('conv1d_valid', [1, 2, 3, 4], [1, -1], 1)
    for key in ('output', 'length', 'receptive_field', 'parameters'): expect.true(key in got, f"Missing required result {key}")

@check("The central length calculation is correct for case 1", category="numerical", concept='dl.convolution')
def numerical_case_1(s):
    got=s.call('conv1d_valid', [1, 2, 3, 4], [1, -1], 1)
    expect.close(got['length'], 3, tol=1e-8, what='length')

@check("The central receptive_field calculation is correct for case 2", category="numerical", concept='dl.convolution')
def numerical_case_2(s):
    got=s.call('conv1d_valid', [1, 2, 3, 4, 5], [0.5, 0.5], 2, 0.1)
    expect.close(got['receptive_field'], 2, tol=1e-8, what='receptive_field')

@check("The diagnostic reports parameters consistently", category="quality", concept='dl.convolution')
def diagnostic_consistency(s):
    got=s.call('conv1d_valid', [1, 2, 3, 4], [1, -1], 1)
    expect.close(got['parameters'], 3, tol=1e-8, what='parameters')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.convolution')
def documented(s):
    expect.true(s.has_docstring('conv1d_valid'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.convolution')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('conv1d_valid'), *([], [], 1))

@check("Hidden check", hidden=True, category="numerical", concept='dl.convolution', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('conv1d_valid', [1, 3, 2, 4], [0.5, -1.0], 2, -0.2)
    expect.equal(got['output'], [-2.7, -3.2], what='output')

@check("Hidden check", hidden=True, category="edge", concept='dl.convolution', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('conv1d_valid'), *([1, 2], [1, 1, 1]))
