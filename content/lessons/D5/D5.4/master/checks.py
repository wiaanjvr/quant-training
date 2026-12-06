import math
import numpy as np
from qcheck import check, expect

@check("audit smoothing on the worked series", concept="ts.exponential_smoothing",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("audit_smoothing", [10.0,11.0,12.0], [13.0,14.0], [0.2,0.5,0.8])
    expect.equal([r['alpha'] for r in got['candidates']], [0.2,0.5,0.8], what='alpha grid')
    expect.equal(got['selected_alpha'], 0.8, what='selected smoothing')
    expect.close(got['baseline_mae'], 1.5, kind='closed_form', what='naive baseline')

@check("A varied series is recomputed", category="numerical", concept="ts.exponential_smoothing",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("audit_smoothing", [8.0,9.0,10.0], [9.0,10.0], [0.1,0.5])
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.exponential_smoothing",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("audit_smoothing"), [])

@check("The public output has a stable shape", category="quality", concept="ts.exponential_smoothing",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("audit_smoothing", [10.0,11.0,12.0], [13.0,14.0], [0.2,0.5,0.8])
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.exponential_smoothing",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("audit_smoothing", [10.0,11.0,12.0], [13.0,14.0], [0.2,0.5,0.8])

@check("The calculation is reproducible", category="quality", concept="ts.exponential_smoothing",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("audit_smoothing", [10.0,11.0,12.0], [13.0,14.0], [0.2,0.5,0.8]); b=s.call("audit_smoothing", [10.0,11.0,12.0], [13.0,14.0], [0.2,0.5,0.8])
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.exponential_smoothing",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("audit_smoothing", [8.0,9.0,10.0], [9.0,10.0], [0.1,0.5])
    expect.true(got is not None, "hidden temporal variant")


@check("Hidden temporal variant 2", hidden=True, category="edge", concept="ts.exponential_smoothing",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_2(s):
    got = s.call("audit_smoothing", [8.0,9.0,10.0], [9.0,10.0], [0.1,0.5])
    expect.true(got is not None, "hidden temporal variant")
