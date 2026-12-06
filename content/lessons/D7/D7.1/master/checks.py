from qcheck import check, expect

@check("The interface returns the required logit evidence", concept='dl.perceptron')
def result_shape(s):
    got=s.call('dense_forward', [0.8, 0.3], [0.6, -0.4], 0.1)
    for key in ('logit', 'output', 'class', 'threshold_margin'): expect.true(key in got, f"Missing required result {key}")

@check("The central output calculation is correct for case 1", category="numerical", concept='dl.perceptron')
def numerical_case_1(s):
    got=s.call('dense_forward', [0.8, 0.3], [0.6, -0.4], 0.1)
    expect.close(got['output'], 0.45999999999999996, tol=1e-8, what='output')

@check("The central class calculation is correct for case 2", category="numerical", concept='dl.perceptron')
def numerical_case_2(s):
    got=s.call('dense_forward', [-0.5, 1.0], [0.4, -0.6], -0.1, 'identity')
    expect.close(got['class'], 0, tol=1e-8, what='class')

@check("The diagnostic reports threshold margin consistently", category="quality", concept='dl.perceptron')
def diagnostic_consistency(s):
    got=s.call('dense_forward', [0.8, 0.3], [0.6, -0.4], 0.1)
    expect.close(got['threshold_margin'], 0.45999999999999996, tol=1e-8, what='threshold_margin')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.perceptron')
def documented(s):
    expect.true(s.has_docstring('dense_forward'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.perceptron')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('dense_forward'), *([], [], 0))

@check("Hidden check", hidden=True, category="numerical", concept='dl.perceptron', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('dense_forward', [0.3, -0.4], [0.2, 0.8], -0.15, 'relu')
    expect.close(got['logit'], -0.41000000000000003, tol=1e-8, what='logit')

@check("Hidden check", hidden=True, category="edge", concept='dl.perceptron', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('dense_forward'), *([1.0], [1.0], 0, 'sigmoid'))
