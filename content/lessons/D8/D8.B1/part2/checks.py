from qcheck import check, expect

@check("The interface returns the required agent return evidence", concept='rl.mdp')
def result_shape(s):
    got=s.call('rebalancing_policy_value', [0.01, 0.02, 0.01], [0.02, -0.01, 0.03], 3, 0.99)
    for key in ('agent_return', 'baseline_return', 'difference', 'effective_blocks', 'agent_wins'): expect.true(key in got, f"Missing required result {key}")

@check("The central baseline_return calculation is correct for case 1", category="numerical", concept='rl.mdp')
def numerical_case_1(s):
    got=s.call('rebalancing_policy_value', [0.01, 0.02, 0.01], [0.02, -0.01, 0.03], 3, 0.99)
    expect.close(got['baseline_return'], 0.039601000000000004, tol=1e-8, what='baseline_return')

@check("The central difference calculation is correct for case 2", category="numerical", concept='rl.mdp')
def numerical_case_2(s):
    got=s.call('rebalancing_policy_value', [0.01, 0.02, 0.01], [0.02, -0.01, 0.03], 3, 0.99)
    expect.close(got['difference'], -9.80000000000078e-05, tol=1e-8, what='difference')

@check("The diagnostic reports agent wins consistently", category="quality", concept='rl.mdp')
def diagnostic_consistency(s):
    got=s.call('rebalancing_policy_value', [0.01, 0.02, 0.01], [0.02, -0.01, 0.03], 3, 0.99)
    expect.close(got['agent_wins'], 2, tol=1e-8, what='agent_wins')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.mdp')
def documented(s):
    expect.true(s.has_docstring('rebalancing_policy_value'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.mdp')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('rebalancing_policy_value'), *([0.1], [0.1, 0.2], 0, 0.99))

@check("Hidden check", hidden=True, category="numerical", concept='rl.mdp', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('rebalancing_policy_value', [0.02, -0.01, 0.03], [0.01, 0.02, 0.01], 4, 0.95)
    expect.close(got['agent_return'], 0.038025, tol=1e-8, what='agent_return')

@check("Hidden check", hidden=True, category="edge", concept='rl.mdp', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('rebalancing_policy_value'), *([0.1], [0.2], 0, 0.99))
