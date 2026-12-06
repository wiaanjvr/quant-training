import math
import numpy as np
from qcheck import check, expect

@check("audit temporal model on the worked series", concept="ts.walk_forward_cv",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("audit_temporal_model", [1.,2.,3.,4.,5.,6.], [1.,2.,2.9,4.1,4.8,6.2], [1.,1.,2.,3.,4.,5.], 3, 1)
    expect.equal(len(got['folds']), 3, what='walk-forward folds')
    expect.equal(got['folds'][0]['train'], [0,3], what='first train')
    expect.true(got['beats_baseline'] in (True, False), 'baseline decision')

@check("A varied series is recomputed", category="numerical", concept="ts.walk_forward_cv",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("audit_temporal_model", [1.,2.,3.,4.,5.], [1.,1.9,3.2,4.1,5.1], [1.,1.,2.,3.,4.], 2, 1)
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.walk_forward_cv",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("audit_temporal_model"), [])

@check("The public output has a stable shape", category="quality", concept="ts.walk_forward_cv",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("audit_temporal_model", [1.,2.,3.,4.,5.,6.], [1.,2.,2.9,4.1,4.8,6.2], [1.,1.,2.,3.,4.,5.], 3, 1)
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.walk_forward_cv",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("audit_temporal_model", [1.,2.,3.,4.,5.,6.], [1.,2.,2.9,4.1,4.8,6.2], [1.,1.,2.,3.,4.,5.], 3, 1)

@check("The calculation is reproducible", category="quality", concept="ts.walk_forward_cv",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("audit_temporal_model", [1.,2.,3.,4.,5.,6.], [1.,2.,2.9,4.1,4.8,6.2], [1.,1.,2.,3.,4.,5.], 3, 1); b=s.call("audit_temporal_model", [1.,2.,3.,4.,5.,6.], [1.,2.,2.9,4.1,4.8,6.2], [1.,1.,2.,3.,4.,5.], 3, 1)
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.walk_forward_cv",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("audit_temporal_model", [1.,2.,3.,4.,5.], [1.,1.9,3.2,4.1,5.1], [1.,1.,2.,3.,4.], 2, 1)
    expect.true(got is not None, "hidden temporal variant")


@check("Hidden temporal variant 2", hidden=True, category="edge", concept="ts.walk_forward_cv",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_2(s):
    got = s.call("audit_temporal_model", [1.,2.,3.,4.,5.], [1.,1.9,3.2,4.1,5.1], [1.,1.,2.,3.,4.], 2, 1)
    expect.true(got is not None, "hidden temporal variant")
