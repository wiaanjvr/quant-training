from qcheck import check, expect

@check("The interface returns the required drifted evidence", concept='rl.portfolio_env')
def result_shape(s):
    got=s.call('portfolio_transition', [0.6, 0.4], [0.5, 0.5], [0.1, -0.02], 0.001)
    for key in ('drifted', 'turnover', 'cost', 'net_before_drift', 'trade_weights'): expect.true(key in got, f"Missing required result {key}")

@check("The central turnover calculation is correct for case 1", category="numerical", concept='rl.portfolio_env')
def numerical_case_1(s):
    got=s.call('portfolio_transition', [0.6, 0.4], [0.5, 0.5], [0.1, -0.02], 0.001)
    expect.close(got['turnover'], 0.12737642585551331, tol=1e-8, what='turnover')

@check("The central cost calculation is correct for case 2", category="numerical", concept='rl.portfolio_env')
def numerical_case_2(s):
    got=s.call('portfolio_transition', [1, 0], [0.8, 0.2], [0.03, 0.01], 0.002)
    expect.close(got['cost'], 0.0007999999999999999, tol=1e-8, what='cost')

@check("The diagnostic reports trade weights consistently", category="quality", concept='rl.portfolio_env')
def diagnostic_consistency(s):
    got=s.call('portfolio_transition', [0.6, 0.4], [0.5, 0.5], [0.1, -0.02], 0.001)
    expect.equal(got['trade_weights'], [-0.12737642585551334, 0.1273764258555133], what='trade_weights')

@check("The implementation is documented at the firm interface", category="quality", concept='rl.portfolio_env')
def documented(s):
    expect.true(s.has_docstring('portfolio_transition'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='rl.portfolio_env')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('portfolio_transition'), *([0.7, 0.2], [0.5, 0.5], [0.1, 0.2]))

@check("Hidden check", hidden=True, category="numerical", concept='rl.portfolio_env', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('portfolio_transition', [0.25, 0.75], [0.5, 0.5], [0.02, -0.03], 0.0015)
    expect.equal(got['drifted'], [0.2595419847328244, 0.7404580152671756], what='drifted')

@check("Hidden check", hidden=True, category="edge", concept='rl.portfolio_env', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('portfolio_transition'), *([-0.1, 1.1], [0.5, 0.5], [0.1, 0.2]))
