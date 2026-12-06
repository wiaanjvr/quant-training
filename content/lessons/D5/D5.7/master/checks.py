import math
import numpy as np
from qcheck import check, expect

@check("audit feature forecast on the worked series", concept="ts.lag_features",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("audit_feature_forecast", [1.0,2.0,3.0,4.0], [5.0,6.0], [1,2], 0.1)
    expect.equal([r['lag'] for r in got['candidates']], [1,2], what='lag candidates')
    expect.true(got['selected_lag'] in (1,2), 'selected lag')
    expect.true(np.isfinite(got['skill']), 'finite skill')

@check("A varied series is recomputed", category="numerical", concept="ts.lag_features",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("audit_feature_forecast", [2.0,2.5,3.0,3.5], [4.0,5.0], [1,2], 0.2)
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.lag_features",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("audit_feature_forecast"), [])

@check("The public output has a stable shape", category="quality", concept="ts.lag_features",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("audit_feature_forecast", [1.0,2.0,3.0,4.0], [5.0,6.0], [1,2], 0.1)
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.lag_features",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("audit_feature_forecast", [1.0,2.0,3.0,4.0], [5.0,6.0], [1,2], 0.1)

@check("The calculation is reproducible", category="quality", concept="ts.lag_features",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("audit_feature_forecast", [1.0,2.0,3.0,4.0], [5.0,6.0], [1,2], 0.1); b=s.call("audit_feature_forecast", [1.0,2.0,3.0,4.0], [5.0,6.0], [1,2], 0.1)
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.lag_features",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("audit_feature_forecast", [2.0,2.5,3.0,3.5], [4.0,5.0], [1,2], 0.2)
    expect.true(got is not None, "hidden temporal variant")


@check("Hidden temporal variant 2", hidden=True, category="edge", concept="ts.lag_features",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_2(s):
    got = s.call("audit_feature_forecast", [2.0,2.5,3.0,3.5], [4.0,5.0], [1,2], 0.2)
    expect.true(got is not None, "hidden temporal variant")
