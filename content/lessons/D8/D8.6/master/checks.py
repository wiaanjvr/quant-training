from qcheck import check, expect

@check("The interface returns the required advantages evidence", concept='rl.actor_critic')
def result_shape(s):
    got=s.call('actor_critic_advantage', [-0.01, 0.03], [0.2, 0.25], [0.25, 0.3], [-1.2, -0.7], 0.99)
    for key in ('advantages', 'actor_signal', 'critic_mse', 'mean_advantage'): expect.true(key in got, f"Missing required result {key}")

@check("The central actor_signal calculation is correct for case 1", category="numerical", concept='rl.actor_critic')
def numerical_case_1(s):
    got=s.call('actor_critic_advantage', [-0.01, 0.03], [0.2, 0.25], [0.25, 0.3], [-1.2, -0.7], 0.99)
    expect.close(got['actor_signal'], -0.049449999999999966, tol=1e-8, what='actor_signal')

@check("The central critic_mse calculation is correct for case 2", category="numerical", concept='rl.actor_critic')
def numerical_case_2(s):
    got=s.call('actor_critic_advantage', [1], [0.8], [0], [-0.5], 0.9, [True])
    expect.close(got['critic_mse'], 0.03999999999999998, tol=1e-8, what='critic_mse')

@check("The diagnostic reports mean advantage consistently", category="quality", concept='rl.actor_critic')
def diagnostic_consistency(s):
    got=s.call('actor_critic_advantage', [-0.01, 0.03], [0.2, 0.25], [0.25, 0.3], [-1.2, -0.7], 0.99)
    expect.close(got['mean_advantage'], 0.05724999999999997, tol=1e-8, what='mean_advantage')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.actor_critic')
def documented(s):
    expect.true(s.has_docstring('actor_critic_advantage'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.actor_critic')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('actor_critic_advantage'), *([], [], [], []))

@check("Hidden check", hidden=True, category="numerical", concept='rl.actor_critic', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('actor_critic_advantage', [0.1, -0.2], [0.2, 0.25], [0.3, 0.1], [-0.8, -0.5], 0.9)
    expect.equal(got['advantages'], [0.16999999999999998, -0.36], what='advantages')

@check("Hidden check", hidden=True, category="edge", concept='rl.actor_critic', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('actor_critic_advantage'), *([1], [], [0], [-1]))
