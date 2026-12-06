from qcheck import check, expect

@check("The interface returns the required nominal evidence", concept='ml.factor_discovery')
def result_shape(s):
    got=s.call('discovery_report', [0.01, 0.04, 0.2, 0.8], 0.05, 100)
    for key in ('nominal', 'bonferroni', 'benjamini_hochberg', 'expected_false', 'trials'): expect.true(key in got, f"Missing required result {key}")

@check("The central bonferroni calculation is correct for case 1", category="numerical", concept='ml.factor_discovery')
def numerical_case_1(s):
    got=s.call('discovery_report', [0.01, 0.04, 0.2, 0.8], 0.05, 100)
    expect.close(got['bonferroni'], 0, tol=1e-8, what='bonferroni')

@check("The central benjamini_hochberg calculation is correct for case 2", category="numerical", concept='ml.factor_discovery')
def numerical_case_2(s):
    got=s.call('discovery_report', [0.001, 0.002, 0.1], 0.05, 10)
    expect.close(got['benjamini_hochberg'], 2, tol=1e-8, what='benjamini_hochberg')

@check("The diagnostic reports trials consistently", category="quality", concept='ml.factor_discovery')
def diagnostic_consistency(s):
    got=s.call('discovery_report', [0.01, 0.04, 0.2, 0.8], 0.05, 100)
    expect.close(got['trials'], 100, tol=1e-8, what='trials')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.factor_discovery')
def documented(s):
    expect.true(s.has_docstring('discovery_report'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.factor_discovery')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('discovery_report'), *([],))

@check("Hidden check", hidden=True, category="numerical", concept='ml.factor_discovery', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('discovery_report', [0.001, 0.03, 0.04, 0.9], 0.05, 50)
    expect.close(got['nominal'], 3, tol=1e-8, what='nominal')

@check("Hidden check", hidden=True, category="edge", concept='ml.factor_discovery', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('discovery_report'), *([-0.1, 0.2],))
