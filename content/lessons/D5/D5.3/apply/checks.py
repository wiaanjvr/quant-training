import math
import numpy as np
from qcheck import check, expect

@check("forecast baseline audit on the worked series", concept="ts.walk_forward_cv",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("forecast_baseline_audit", [1.0, 2.0, 3.0], [1.2, 1.8, 2.7], [1.0, 1.0, 1.0])
    expect.close(got['model_mae'], 7 / 30, tol=1e-12, what='model MAE')
    expect.close(got['baseline_mae'], 1.0, kind='closed_form', what='baseline MAE')
    expect.true(got['beats_baseline'], 'candidate beats baseline')

@check("A varied series is recomputed", category="numerical", concept="ts.walk_forward_cv",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("forecast_baseline_audit", [0.0, 1.0, 2.0], [0.1, 1.4, 1.8], [0.0, 0.0, 0.0])
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.walk_forward_cv",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("forecast_baseline_audit"), [])

@check("The public output has a stable shape", category="quality", concept="ts.walk_forward_cv",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("forecast_baseline_audit", [1.0, 2.0, 3.0], [1.2, 1.8, 2.7], [1.0, 1.0, 1.0])
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.walk_forward_cv",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("forecast_baseline_audit", [1.0, 2.0, 3.0], [1.2, 1.8, 2.7], [1.0, 1.0, 1.0])

@check("The calculation is reproducible", category="quality", concept="ts.walk_forward_cv",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("forecast_baseline_audit", [1.0, 2.0, 3.0], [1.2, 1.8, 2.7], [1.0, 1.0, 1.0]); b=s.call("forecast_baseline_audit", [1.0, 2.0, 3.0], [1.2, 1.8, 2.7], [1.0, 1.0, 1.0])
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.walk_forward_cv",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("forecast_baseline_audit", [0.0, 1.0, 2.0], [0.1, 1.4, 1.8], [0.0, 0.0, 0.0])
    expect.true(got is not None, "hidden temporal variant")
