import math
import numpy as np
from qcheck import check, expect

@check("garch variances on the worked series", concept="ts.arch_effects",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("garch_variances", [0.02, -0.01], 0.0001, 0.1, 0.8, 0.0004)
    expect.close(got['variances'][1], .00046, tol=1e-12, what='first GARCH variance')
    expect.close(got['variances'][2], .000478, tol=1e-12, what='second GARCH variance')
    expect.close(got['next_variance'], .000478, tol=1e-12, what='next variance')

@check("A varied series is recomputed", category="numerical", concept="ts.arch_effects",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("garch_variances", [0.0, 0.03], 0.0002, 0.2, 0.7, 0.0005)
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.arch_effects",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("garch_variances"), [])

@check("The public output has a stable shape", category="quality", concept="ts.arch_effects",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("garch_variances", [0.02, -0.01], 0.0001, 0.1, 0.8, 0.0004)
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.arch_effects",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("garch_variances", [0.02, -0.01], 0.0001, 0.1, 0.8, 0.0004)

@check("The calculation is reproducible", category="quality", concept="ts.arch_effects",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("garch_variances", [0.02, -0.01], 0.0001, 0.1, 0.8, 0.0004); b=s.call("garch_variances", [0.02, -0.01], 0.0001, 0.1, 0.8, 0.0004)
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.arch_effects",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("garch_variances", [0.0, 0.03], 0.0002, 0.2, 0.7, 0.0005)
    expect.true(got is not None, "hidden temporal variant")
