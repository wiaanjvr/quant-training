import math
import numpy as np
from qcheck import check, expect

@check("holt forecast on the worked series", concept="ts.exponential_smoothing",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("holt_forecast", [1.0, 2.0, 3.0], 0.5, 0.5, 2)
    expect.close(got['level'], 3.0, tol=1e-12, what='Holt level')
    expect.close(got['trend'], 1.0, tol=1e-12, what='Holt trend')
    expect.seq_close(got['forecast'], [4.0,5.0], tol=1e-12, what='Holt forecast')

@check("A varied series is recomputed", category="numerical", concept="ts.exponential_smoothing",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("holt_forecast", [10.0, 8.0, 7.0], 0.3, 0.4, 1)
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.exponential_smoothing",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("holt_forecast"), [])

@check("The public output has a stable shape", category="quality", concept="ts.exponential_smoothing",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("holt_forecast", [1.0, 2.0, 3.0], 0.5, 0.5, 2)
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.exponential_smoothing",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("holt_forecast", [1.0, 2.0, 3.0], 0.5, 0.5, 2)

@check("The calculation is reproducible", category="quality", concept="ts.exponential_smoothing",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("holt_forecast", [1.0, 2.0, 3.0], 0.5, 0.5, 2); b=s.call("holt_forecast", [1.0, 2.0, 3.0], 0.5, 0.5, 2)
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.exponential_smoothing",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("holt_forecast", [10.0, 8.0, 7.0], 0.3, 0.4, 1)
    expect.true(got is not None, "hidden temporal variant")
