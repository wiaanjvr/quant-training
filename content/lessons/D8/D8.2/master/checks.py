from qcheck import check, expect

@check("The interface returns the required action value evidence", concept='rl.policies')
def result_shape(s):
    got=s.call('bellman_backup', [0.04, 0.02], [0.1, 0.6], [0.3, 0.7], 0.9)
    for key in ('action_value', 'immediate', 'continuation', 'transitions'): expect.true(key in got, f"Missing required result {key}")

@check("The central immediate calculation is correct for case 1", category="numerical", concept='rl.policies')
def numerical_case_1(s):
    got=s.call('bellman_backup', [0.04, 0.02], [0.1, 0.6], [0.3, 0.7], 0.9)
    expect.close(got['immediate'], 0.026, tol=1e-8, what='immediate')

@check("The central continuation calculation is correct for case 2", category="numerical", concept='rl.policies')
def numerical_case_2(s):
    got=s.call('bellman_backup', [1, 0], [0, 2], [0.5, 0.5], 0.5)
    expect.close(got['continuation'], 0.5, tol=1e-8, what='continuation')

@check("The diagnostic reports transitions consistently", category="quality", concept='rl.policies')
def diagnostic_consistency(s):
    got=s.call('bellman_backup', [0.04, 0.02], [0.1, 0.6], [0.3, 0.7], 0.9)
    expect.close(got['transitions'], 2, tol=1e-8, what='transitions')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.policies')
def documented(s):
    expect.true(s.has_docstring('bellman_backup'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.policies')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('bellman_backup'), *([], [], []))

@check("Hidden check", hidden=True, category="numerical", concept='rl.policies', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('bellman_backup', [-0.1, 0.3], [0.2, 0.4], [0.6, 0.4], 0.8)
    expect.close(got['action_value'], 0.2840000000000001, tol=1e-8, what='action_value')

@check("Hidden check", hidden=True, category="edge", concept='rl.policies', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('bellman_backup'), *([1], [1], [0.5]))
