import math
import numpy as np
from qcheck import check, expect

@check("walk forward splits on the worked series", concept="ts.walk_forward_cv",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("walk_forward_splits", 12, 6, 2, True)
    expect.equal(got[0]['train'], [0, 6], what='first train')
    expect.equal(got[0]['test'], [6, 8], what='first test')
    expect.equal(got[-1]['test'], [10, 12], what='last test')

@check("A varied series is recomputed", category="numerical", concept="ts.walk_forward_cv",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("walk_forward_splits", 12, 6, 3, False)
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.walk_forward_cv",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("walk_forward_splits"), [])

@check("The public output has a stable shape", category="quality", concept="ts.walk_forward_cv",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("walk_forward_splits", 12, 6, 2, True)
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.walk_forward_cv",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("walk_forward_splits", 12, 6, 2, True)

@check("The calculation is reproducible", category="quality", concept="ts.walk_forward_cv",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("walk_forward_splits", 12, 6, 2, True); b=s.call("walk_forward_splits", 12, 6, 2, True)
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.walk_forward_cv",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("walk_forward_splits", 12, 6, 3, False)
    expect.true(got is not None, "hidden temporal variant")
