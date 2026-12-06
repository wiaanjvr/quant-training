from qcheck import check, expect

@check("The interface returns the required return evidence", concept='rl.mdp')
def result_shape(s):
    got=s.call('mdp_return', [1, 2, -1], 0.9)
    for key in ('return', 'last_reward', 'horizon', 'terminal'): expect.true(key in got, f"Missing required result {key}")

@check("The central last_reward calculation is correct for case 1", category="numerical", concept='rl.mdp')
def numerical_case_1(s):
    got=s.call('mdp_return', [1, 2, -1], 0.9)
    expect.close(got['last_reward'], -1.0, tol=1e-8, what='last_reward')

@check("The central horizon calculation is correct for case 2", category="numerical", concept='rl.mdp')
def numerical_case_2(s):
    got=s.call('mdp_return', [1, 1, 1], 0.5, True)
    expect.close(got['horizon'], 3, tol=1e-8, what='horizon')

@check("The diagnostic reports terminal consistently", category="quality", concept='rl.mdp')
def diagnostic_consistency(s):
    got=s.call('mdp_return', [1, 2, -1], 0.9)
    expect.equal(got['terminal'], False, what='terminal')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.mdp')
def documented(s):
    expect.true(s.has_docstring('mdp_return'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.mdp')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('mdp_return'), *([],))

@check("Hidden check", hidden=True, category="numerical", concept='rl.mdp', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('mdp_return', [0], 0.0)
    expect.close(got['return'], 0.0, tol=1e-8, what='return')

@check("Hidden check", hidden=True, category="edge", concept='rl.mdp', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('mdp_return'), *([1], 1.2))
