from qcheck import check, expect

@check("The interface returns the required eligible evidence", concept='rl.mdp')
def result_shape(s):
    got=s.call('rl_deployment_decision', 1.1, 1.0, 0.7, 0.01, 0.03)
    for key in ('eligible', 'decision', 'net_increment', 'caveat'): expect.true(key in got, f"Missing required result {key}")

@check("The central decision calculation is correct for case 1", category="numerical", concept='rl.mdp')
def numerical_case_1(s):
    got=s.call('rl_deployment_decision', 1.1, 1.0, 0.7, 0.01, 0.03)
    expect.equal(got['decision'], 'controlled shadow deployment', what='decision')

@check("The central net_increment calculation is correct for case 2", category="numerical", concept='rl.mdp')
def numerical_case_2(s):
    got=s.call('rl_deployment_decision', 1.1, 1.0, 0.7, 0.01, 0.03)
    expect.close(got['net_increment'], 0.09000000000000008, tol=1e-8, what='net_increment')

@check("The diagnostic reports caveat consistently", category="quality", concept='rl.mdp')
def diagnostic_consistency(s):
    got=s.call('rl_deployment_decision', 1.1, 1.0, 0.7, 0.01, 0.03)
    expect.equal(got['caveat'], 'One simulated market history and historical results are not proof of future client outcomes; execution authority stays with the firm.', what='caveat')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.mdp')
def documented(s):
    expect.true(s.has_docstring('rl_deployment_decision'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.mdp')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('rl_deployment_decision'), *(1, 1, -1, 0.1, 0.1))

@check("Hidden check", hidden=True, category="numerical", concept='rl.mdp', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('rl_deployment_decision', 1.2, 1.0, 0.8, 0.01, 0.04)
    expect.equal(got['eligible'], True, what='eligible')

@check("Hidden check", hidden=True, category="edge", concept='rl.mdp', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('rl_deployment_decision'), *(1, 1, 0.8, -0.1, 0.1))
