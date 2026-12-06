import math
import numpy as np
from qcheck import check, expect

@check("evaluate volatility on the worked series", concept="ts.arch_effects",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("evaluate_volatility", [0.0004,0.0009], [0.0005,0.001], [0.0006,0.0012])
    expect.true(got['model_qlike'] < got['baseline_qlike'] + 1, 'QLIKE scale')
    expect.close(got['improvement'], got['baseline_qlike']-got['model_qlike'], tol=1e-12, what='loss improvement')
    expect.true(got['beats_baseline'] in (True,False), 'baseline decision')

@check("A varied series is recomputed", category="numerical", concept="ts.arch_effects",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("evaluate_volatility", [0.0004,0.002], [0.0006,0.0015], [0.0005,0.002])
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.arch_effects",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("evaluate_volatility"), [])

@check("The public output has a stable shape", category="quality", concept="ts.arch_effects",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("evaluate_volatility", [0.0004,0.0009], [0.0005,0.001], [0.0006,0.0012])
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.arch_effects",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("evaluate_volatility", [0.0004,0.0009], [0.0005,0.001], [0.0006,0.0012])

@check("The calculation is reproducible", category="quality", concept="ts.arch_effects",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("evaluate_volatility", [0.0004,0.0009], [0.0005,0.001], [0.0006,0.0012]); b=s.call("evaluate_volatility", [0.0004,0.0009], [0.0005,0.001], [0.0006,0.0012])
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.arch_effects",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("evaluate_volatility", [0.0004,0.002], [0.0006,0.0015], [0.0005,0.002])
    expect.true(got is not None, "hidden temporal variant")
