from qcheck import check, expect

@check("The interface returns the required weights evidence", concept='ml.vol_forecast_blend')
def result_shape(s):
    got=s.call('blend_volatility', [0.1, 0.2], [0.12, 0.18], [0.11, 0.3], [0.11, 0.19])
    for key in ('weights', 'blended', 'rmse', 'errors'): expect.true(key in got, f"Missing required result {key}")

@check("The central blended calculation is correct for case 1", category="numerical", concept='ml.vol_forecast_blend')
def numerical_case_1(s):
    got=s.call('blend_volatility', [0.1, 0.2], [0.12, 0.18], [0.11, 0.3], [0.11, 0.19])
    expect.equal(got['blended'], [0.11000000000000001, 0.19090163935305698], what='blended')

@check("The central rmse calculation is correct for case 2", category="numerical", concept='ml.vol_forecast_blend')
def numerical_case_2(s):
    got=s.call('blend_volatility', [0.1], [0.2], [0.1], [0.15])
    expect.close(got['rmse'], 0.01666666666666669, tol=1e-8, what='rmse')

@check("The diagnostic reports errors consistently", category="quality", concept='ml.vol_forecast_blend')
def diagnostic_consistency(s):
    got=s.call('blend_volatility', [0.1, 0.2], [0.12, 0.18], [0.11, 0.3], [0.11, 0.19])
    expect.equal(got['errors'], [0.00010000000000000005, 0.00010000000000000005, 0.006049999999999999], what='errors')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.vol_forecast_blend')
def documented(s):
    expect.true(s.has_docstring('blend_volatility'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.vol_forecast_blend')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('blend_volatility'), *([], [], [], []))

@check("Hidden check", hidden=True, category="numerical", concept='ml.vol_forecast_blend', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('blend_volatility', [0.2, 0.1], [0.18, 0.12], [0.25, 0.15], [0.19, 0.11])
    expect.equal(got['weights'], [0.4905660376468494, 0.4905660376468494, 0.018867924706301182], what='weights')

@check("Hidden check", hidden=True, category="edge", concept='ml.vol_forecast_blend', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('blend_volatility'), *([1], [1], [], [1]))
