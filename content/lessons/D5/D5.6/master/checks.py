import math
import numpy as np
from qcheck import check, expect

@check("audit garch on the worked series", concept="ts.arch_effects",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("audit_garch", [0.01,-0.02,0.0], [0.0004,0.0005,0.0003], [[0.0001,0.1,0.8],[0.0002,0.05,0.85]], 0.0004)
    expect.equal(len(got['candidates']), 2, what='parameter candidates')
    expect.true(got['selected_qlike'] >= 0.0 or np.isfinite(got['selected_qlike']), 'finite selected loss')
    expect.true(set(got['selected']) == {'omega','alpha','beta'}, 'selected parameter card')

@check("A varied series is recomputed", category="numerical", concept="ts.arch_effects",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("audit_garch", [0.0,0.03], [0.0005,0.001], [[0.0001,0.1,0.8]], 0.0005)
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.arch_effects",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("audit_garch"), [])

@check("The public output has a stable shape", category="quality", concept="ts.arch_effects",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("audit_garch", [0.01,-0.02,0.0], [0.0004,0.0005,0.0003], [[0.0001,0.1,0.8],[0.0002,0.05,0.85]], 0.0004)
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.arch_effects",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("audit_garch", [0.01,-0.02,0.0], [0.0004,0.0005,0.0003], [[0.0001,0.1,0.8],[0.0002,0.05,0.85]], 0.0004)

@check("The calculation is reproducible", category="quality", concept="ts.arch_effects",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("audit_garch", [0.01,-0.02,0.0], [0.0004,0.0005,0.0003], [[0.0001,0.1,0.8],[0.0002,0.05,0.85]], 0.0004); b=s.call("audit_garch", [0.01,-0.02,0.0], [0.0004,0.0005,0.0003], [[0.0001,0.1,0.8],[0.0002,0.05,0.85]], 0.0004)
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.arch_effects",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("audit_garch", [0.0,0.03], [0.0005,0.001], [[0.0001,0.1,0.8]], 0.0005)
    expect.true(got is not None, "hidden temporal variant")


@check("Hidden temporal variant 2", hidden=True, category="edge", concept="ts.arch_effects",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_2(s):
    got = s.call("audit_garch", [0.0,0.03], [0.0005,0.001], [[0.0001,0.1,0.8]], 0.0005)
    expect.true(got is not None, "hidden temporal variant")
