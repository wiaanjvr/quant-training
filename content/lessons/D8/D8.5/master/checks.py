from qcheck import check, expect

@check("The interface returns the required weights evidence", concept='rl.policy_gradient')
def result_shape(s):
    got=s.call('reinforce_weights', [[0.25, 0.75], [0.4, 0.6]], [0, 1], [0.6, -0.1], [0.2, 0.0], 0.1)
    for key in ('weights', 'mean_advantage', 'absolute_scale', 'steps'): expect.true(key in got, f"Missing required result {key}")

@check("The central mean_advantage calculation is correct for case 1", category="numerical", concept='rl.policy_gradient')
def numerical_case_1(s):
    got=s.call('reinforce_weights', [[0.25, 0.75], [0.4, 0.6]], [0, 1], [0.6, -0.1], [0.2, 0.0], 0.1)
    expect.close(got['mean_advantage'], 0.14999999999999997, tol=1e-8, what='mean_advantage')

@check("The central absolute_scale calculation is correct for case 2", category="numerical", concept='rl.policy_gradient')
def numerical_case_2(s):
    got=s.call('reinforce_weights', [[0.2, 0.3, 0.5]], [2], [0.4], [0.1])
    expect.close(got['absolute_scale'], 0.06000000000000001, tol=1e-8, what='absolute_scale')

@check("The diagnostic reports steps consistently", category="quality", concept='rl.policy_gradient')
def diagnostic_consistency(s):
    got=s.call('reinforce_weights', [[0.25, 0.75], [0.4, 0.6]], [0, 1], [0.6, -0.1], [0.2, 0.0], 0.1)
    expect.close(got['steps'], 2, tol=1e-8, what='steps')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.policy_gradient')
def documented(s):
    expect.true(s.has_docstring('reinforce_weights'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.policy_gradient')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('reinforce_weights'), *([], [], [], []))

@check("Hidden check", hidden=True, category="numerical", concept='rl.policy_gradient', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('reinforce_weights', [[0.1, 0.9], [0.6, 0.4]], [1, 0], [0.5, -0.2], [0.2, -0.1], 0.05)
    expect.equal(got['weights'], [0.016666666666666666, -0.008333333333333335], what='weights')

@check("Hidden check", hidden=True, category="edge", concept='rl.policy_gradient', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('reinforce_weights'), *([[0.5, 0.5]], [2], [1], [0]))
