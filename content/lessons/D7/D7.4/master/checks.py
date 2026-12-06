from qcheck import check, expect

@check("The interface returns the required initial loss evidence", concept='dl.tensors_autograd')
def result_shape(s):
    got=s.call('torch_linear_step', [[1, 2], [0, 1]], [1.5, 0.5], [0.2, -0.1], 0.05, 0.1)
    for key in ('initial_loss', 'weights', 'bias', 'predictions'): expect.true(key in got, f"Missing required result {key}")

@check("The central weights calculation is correct for case 1", category="numerical", concept='dl.tensors_autograd')
def numerical_case_1(s):
    got=s.call('torch_linear_step', [[1, 2], [0, 1]], [1.5, 0.5], [0.2, -0.1], 0.05, 0.1)
    expect.equal(got['weights'], [0.3450000286102295, 0.24500000476837158], what='weights')

@check("The central bias calculation is correct for case 2", category="numerical", concept='dl.tensors_autograd')
def numerical_case_2(s):
    got=s.call('torch_linear_step', [[0], [1]], [0, 1], [0.4], 0.0, 0.1)
    expect.close(got['bias'], 0.06000000238418579, tol=1e-8, what='bias')

@check("The diagnostic reports predictions consistently", category="quality", concept='dl.tensors_autograd')
def diagnostic_consistency(s):
    got=s.call('torch_linear_step', [[1, 2], [0, 1]], [1.5, 0.5], [0.2, -0.1], 0.05, 0.1)
    expect.equal(got['predictions'], [1.0850000381469727, 0.4950000047683716], what='predictions')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.tensors_autograd')
def documented(s):
    expect.true(s.has_docstring('torch_linear_step'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.tensors_autograd')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('torch_linear_step'), *([], [], [], 0))

@check("Hidden check", hidden=True, category="numerical", concept='dl.tensors_autograd', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('torch_linear_step', [[1], [2]], [3, 4], [0.5], 0.0, 0.05)
    expect.close(got['initial_loss'], 7.625, tol=1e-8, what='initial_loss')

@check("Hidden check", hidden=True, category="edge", concept='dl.tensors_autograd', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('torch_linear_step'), *([[1]], [1, 2], [1], 0))
