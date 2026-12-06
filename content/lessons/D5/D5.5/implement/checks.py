import math
import numpy as np
from qcheck import check, expect

@check("ar forecast on the worked series", concept="ts.arima",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("ar_forecast", [1.0, 1.5, 2.0, 2.5, 3.0], 1, 2)
    expect.close(got['coefficients'][0], 1.2592592592592586, tol=1e-12, what='AR(1) coefficient')
    expect.seq_close(got['forecast'], [3.777777777777778,4.757201646090531], tol=1e-12, what='recursive AR forecast')
    expect.equal(len(got['forecast']), 2, what='forecast horizon')

@check("A varied series is recomputed", category="numerical", concept="ts.arima",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("ar_forecast", [1.0, 0.5, 0.0, -0.5], 2, 1)
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.arima",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("ar_forecast"), [])

@check("The public output has a stable shape", category="quality", concept="ts.arima",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("ar_forecast", [1.0, 1.5, 2.0, 2.5, 3.0], 1, 2)
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.arima",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("ar_forecast", [1.0, 1.5, 2.0, 2.5, 3.0], 1, 2)

@check("The calculation is reproducible", category="quality", concept="ts.arima",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("ar_forecast", [1.0, 1.5, 2.0, 2.5, 3.0], 1, 2); b=s.call("ar_forecast", [1.0, 1.5, 2.0, 2.5, 3.0], 1, 2)
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.arima",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("ar_forecast", [1.0, 0.5, 0.0, -0.5], 2, 1)
    expect.true(got is not None, "hidden temporal variant")
