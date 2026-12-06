from qcheck import check, expect

@check("The interface returns the required targets evidence", concept='rl.dqn')
def result_shape(s):
    got=s.call('dqn_targets', [0.1, -0.2], [[1, 2], [3, 1]], [False, True], [1.5, 0.2], 0.99)
    for key in ('targets', 'mean_td_error', 'mean_squared_td', 'terminal_targets'): expect.true(key in got, f"Missing required result {key}")

@check("The central mean_td_error calculation is correct for case 1", category="numerical", concept='rl.dqn')
def numerical_case_1(s):
    got=s.call('dqn_targets', [0.1, -0.2], [[1, 2], [3, 1]], [False, True], [1.5, 0.2], 0.99)
    expect.close(got['mean_td_error'], -0.09000000000000002, tol=1e-8, what='mean_td_error')

@check("The central mean_squared_td calculation is correct for case 2", category="numerical", concept='rl.dqn')
def numerical_case_2(s):
    got=s.call('dqn_targets', [1], [[0, 0]], [True], [0.8])
    expect.close(got['mean_squared_td'], 0.03999999999999998, tol=1e-8, what='mean_squared_td')

@check("The diagnostic reports terminal targets consistently", category="quality", concept='rl.dqn')
def diagnostic_consistency(s):
    got=s.call('dqn_targets', [0.1, -0.2], [[1, 2], [3, 1]], [False, True], [1.5, 0.2], 0.99)
    expect.close(got['terminal_targets'], 1, tol=1e-8, what='terminal_targets')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.dqn')
def documented(s):
    expect.true(s.has_docstring('dqn_targets'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.dqn')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('dqn_targets'), *([], [], [], []))

@check("Hidden check", hidden=True, category="numerical", concept='rl.dqn', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('dqn_targets', [0.2], [[0.5, 0.8]], [False], [0.4], 0.95)
    expect.equal(got['targets'], [0.96], what='targets')

@check("Hidden check", hidden=True, category="edge", concept='rl.dqn', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('dqn_targets'), *([1], [[2]], [False], []))
