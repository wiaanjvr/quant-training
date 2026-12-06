from qcheck import check, expect

@check("The interface returns the required target evidence", concept='rl.td_learning')
def result_shape(s):
    got=s.call('q_update', 1, 0.4, [0.8, 1.2], 0.2, 0.95)
    for key in ('target', 'td_error', 'updated', 'bootstrap'): expect.true(key in got, f"Missing required result {key}")

@check("The central td_error calculation is correct for case 1", category="numerical", concept='rl.td_learning')
def numerical_case_1(s):
    got=s.call('q_update', 1, 0.4, [0.8, 1.2], 0.2, 0.95)
    expect.close(got['td_error'], 0.54, tol=1e-8, what='td_error')

@check("The central updated calculation is correct for case 2", category="numerical", concept='rl.td_learning')
def numerical_case_2(s):
    got=s.call('q_update', 2, -1, [], 0.5, 0.9, True)
    expect.close(got['updated'], 0.5, tol=1e-8, what='updated')

@check("The diagnostic reports bootstrap consistently", category="quality", concept='rl.td_learning')
def diagnostic_consistency(s):
    got=s.call('q_update', 1, 0.4, [0.8, 1.2], 0.2, 0.95)
    expect.close(got['bootstrap'], 1.14, tol=1e-8, what='bootstrap')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.td_learning')
def documented(s):
    expect.true(s.has_docstring('q_update'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.td_learning')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('q_update'), *(1, 0, [], 0.2))

@check("Hidden check", hidden=True, category="numerical", concept='rl.td_learning', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('q_update', 0.5, -0.1, [0.3, 0.8], 0.4, 0.9)
    expect.close(got['target'], 0.6200000000000001, tol=1e-8, what='target')

@check("Hidden check", hidden=True, category="edge", concept='rl.td_learning', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('q_update'), *(1, 0, [1], 0))
