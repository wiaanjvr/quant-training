from qcheck import check, expect

@check("The interface returns the required reward evidence", concept='rl.mdp')
def result_shape(s):
    got=s.call('portfolio_mdp_step', [0.5, 0.5], [0.4, 0.6], [0.04, 0.01], 0.001, 0.99)
    for key in ('reward', 'turnover', 'cost', 'discounted_reward', 'next_weights'): expect.true(key in got, f"Missing required result {key}")

@check("The central turnover calculation is correct for case 1", category="numerical", concept='rl.mdp')
def numerical_case_1(s):
    got=s.call('portfolio_mdp_step', [0.5, 0.5], [0.4, 0.6], [0.04, 0.01], 0.001, 0.99)
    expect.close(got['turnover'], 0.09999999999999998, tol=1e-8, what='turnover')

@check("The central cost calculation is correct for case 2", category="numerical", concept='rl.mdp')
def numerical_case_2(s):
    got=s.call('portfolio_mdp_step', [0.5, 0.5], [0.4, 0.6], [0.04, 0.01], 0.001, 0.99)
    expect.close(got['cost'], 0.00019999999999999996, tol=1e-8, what='cost')

@check("The diagnostic reports next weights consistently", category="quality", concept='rl.mdp')
def diagnostic_consistency(s):
    got=s.call('portfolio_mdp_step', [0.5, 0.5], [0.4, 0.6], [0.04, 0.01], 0.001, 0.99)
    expect.equal(got['next_weights'], [0.4, 0.6], what='next_weights')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.mdp')
def documented(s):
    expect.true(s.has_docstring('portfolio_mdp_step'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.mdp')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('portfolio_mdp_step'), *([0.5], [0.2, 0.8], [0.1], 0.001, 0.99))

@check("Hidden check", hidden=True, category="numerical", concept='rl.mdp', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('portfolio_mdp_step', [0.8, 0.2], [0.2, 0.8], [-0.02, 0.05], 0.002, 0.95)
    expect.close(got['reward'], 0.033600000000000005, tol=1e-8, what='reward')

@check("Hidden check", hidden=True, category="edge", concept='rl.mdp', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('portfolio_mdp_step'), *([0.5, 0.5], [0.2, 0.8], [], 0.001, 0.99))
