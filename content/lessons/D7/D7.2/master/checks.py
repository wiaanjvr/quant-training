from qcheck import check, expect

@check("The interface returns the required mean evidence", concept='dl.activations')
def result_shape(s):
    got=s.call('loss_report', [0.1, 0.2], [0.3, -0.1])
    for key in ('mean', 'largest', 'mean_gradient', 'kind'): expect.true(key in got, f"Missing required result {key}")

@check("The central largest calculation is correct for case 1", category="numerical", concept='dl.activations')
def numerical_case_1(s):
    got=s.call('loss_report', [0.1, 0.2], [0.3, -0.1])
    expect.close(got['largest'], 0.09000000000000002, tol=1e-8, what='largest')

@check("The central mean_gradient calculation is correct for case 2", category="numerical", concept='dl.activations')
def numerical_case_2(s):
    got=s.call('loss_report', [0, 0], [0.3, -0.3], 'huber', 0.1)
    expect.close(got['mean_gradient'], 0.0, tol=1e-8, what='mean_gradient')

@check("The diagnostic reports kind consistently", category="quality", concept='dl.activations')
def diagnostic_consistency(s):
    got=s.call('loss_report', [0.1, 0.2], [0.3, -0.1])
    expect.equal(got['kind'], 'mse', what='kind')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.activations')
def documented(s):
    expect.true(s.has_docstring('loss_report'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.activations')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('loss_report'), *([], []))

@check("Hidden check", hidden=True, category="numerical", concept='dl.activations', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('loss_report', [1.0, 2.0], [0.5, 2.5], 'quantile', 0.1)
    expect.close(got['mean'], 0.25, tol=1e-8, what='mean')

@check("Hidden check", hidden=True, category="edge", concept='dl.activations', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('loss_report'), *([1], [1], 'bad'))
