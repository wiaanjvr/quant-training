from qcheck import check, expect

@check("The interface returns the required probability evidence", concept='dl.backpropagation')
def result_shape(s):
    got=s.call('neuron_backward', [0.8, 0.3], 1, [0.4, -0.2], 0.1)
    for key in ('probability', 'loss', 'grad_weights', 'grad_bias'): expect.true(key in got, f"Missing required result {key}")

@check("The central loss calculation is correct for case 1", category="numerical", concept='dl.backpropagation')
def numerical_case_1(s):
    got=s.call('neuron_backward', [0.8, 0.3], 1, [0.4, -0.2], 0.1)
    expect.close(got['loss'], 0.5292604490302842, tol=1e-8, what='loss')

@check("The central grad_weights calculation is correct for case 2", category="numerical", concept='dl.backpropagation')
def numerical_case_2(s):
    got=s.call('neuron_backward', [2, -1], 0, [-0.5, 0.7], 0.2)
    expect.equal(got['grad_weights'], [0.36485104761271264, -0.18242552380635632], what='grad_weights')

@check("The diagnostic reports grad bias consistently", category="quality", concept='dl.backpropagation')
def diagnostic_consistency(s):
    got=s.call('neuron_backward', [0.8, 0.3], 1, [0.4, -0.2], 0.1)
    expect.close(got['grad_bias'], -0.41095956594133487, tol=1e-8, what='grad_bias')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.backpropagation')
def documented(s):
    expect.true(s.has_docstring('neuron_backward'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.backpropagation')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('neuron_backward'), *([], 0, [], 0))

@check("Hidden check", hidden=True, category="numerical", concept='dl.backpropagation', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('neuron_backward', [0.5, 0.5], 0, [0.3, -0.6], -0.2)
    expect.close(got['probability'], 0.41338242108267, tol=1e-8, what='probability')

@check("Hidden check", hidden=True, category="edge", concept='dl.backpropagation', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('neuron_backward'), *([1], 2, [1], 0))
