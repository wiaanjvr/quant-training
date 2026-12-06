from qcheck import check, expect

@check("The interface returns the required eligible evidence", concept='dl.loss_functions')
def result_shape(s):
    got=s.call('network_committee_decision', 0.02, 0.025, 0.03, 0.01, 0)
    for key in ('eligible', 'decision', 'best_mse', 'caveat'): expect.true(key in got, f"Missing required result {key}")

@check("The central decision calculation is correct for case 1", category="numerical", concept='dl.loss_functions')
def numerical_case_1(s):
    got=s.call('network_committee_decision', 0.02, 0.025, 0.03, 0.01, 0)
    expect.equal(got['decision'], 'retain simpler model', what='decision')

@check("The central best_mse calculation is correct for case 2", category="numerical", concept='dl.loss_functions')
def numerical_case_2(s):
    got=s.call('network_committee_decision', 0.02, 0.025, 0.03, 0.01, 0)
    expect.close(got['best_mse'], 0.02, tol=1e-8, what='best_mse')

@check("The diagnostic reports caveat consistently", category="quality", concept='dl.loss_functions')
def diagnostic_consistency(s):
    got=s.call('network_committee_decision', 0.02, 0.025, 0.03, 0.01, 0)
    expect.equal(got['caveat'], 'Historical predictive performance is not proof of future results and client authority remains with the firm.', what='caveat')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.loss_functions')
def documented(s):
    expect.true(s.has_docstring('network_committee_decision'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.loss_functions')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('network_committee_decision'), *(0.1, 0.1, 0.1, 0, 0))

@check("Hidden check", hidden=True, category="numerical", concept='dl.loss_functions', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('network_committee_decision', 0.01, 0.02, 0.03, 0.005, 0.0)
    expect.equal(got['eligible'], True, what='eligible')

@check("Hidden check", hidden=True, category="edge", concept='dl.loss_functions', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('network_committee_decision'), *(0.1, 0.1, 0.1, -0.1, 0))
