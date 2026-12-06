import math
import numpy as np
from qcheck import check, expect

@check("decompose series on the worked series", concept="ts.decomposition",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("decompose_series", [1.0, 2.0, 3.0, 2.0, 3.0, 4.0], 2)
    expect.true(all(len(got[key]) == 6 for key in ('trend','seasonal','residual')), 'aligned components')
    expect.close(sum(got['seasonal']) / 6, 0.0, tol=1e-10, what='seasonal mean')
    expect.close(sum(got['residual']) / 6, 1/3, tol=1e-10, what='residual mean')

@check("A varied series is recomputed", category="numerical", concept="ts.decomposition",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("decompose_series", [2.0, 3.0, 4.0, 3.0, 4.0, 5.0], 3)
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.decomposition",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("decompose_series"), [])

@check("The public output has a stable shape", category="quality", concept="ts.decomposition",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("decompose_series", [1.0, 2.0, 3.0, 2.0, 3.0, 4.0], 2)
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.decomposition",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("decompose_series", [1.0, 2.0, 3.0, 2.0, 3.0, 4.0], 2)

@check("The calculation is reproducible", category="quality", concept="ts.decomposition",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("decompose_series", [1.0, 2.0, 3.0, 2.0, 3.0, 4.0], 2); b=s.call("decompose_series", [1.0, 2.0, 3.0, 2.0, 3.0, 4.0], 2)
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.decomposition",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("decompose_series", [2.0, 3.0, 4.0, 3.0, 4.0, 5.0], 3)
    expect.true(got is not None, "hidden temporal variant")
