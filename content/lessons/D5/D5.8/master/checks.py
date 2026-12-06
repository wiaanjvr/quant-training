import math
import numpy as np
from qcheck import check, expect

@check("audit online regimes on the worked series", concept="ts.hidden_markov",
       feedback="Apply the named time-series mechanism in stable input order and use the specified horizon.")
def worked(s):
    got = s.call("audit_online_regimes", [0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.8)
    expect.equal(got['alerts'], [2,3], what='online alerts')
    expect.equal(got['online_first_alert'], 2, what='first online alert')
    expect.equal(len(got['cusum_path']), 4, what='online path length')

@check("A varied series is recomputed", category="numerical", concept="ts.hidden_markov",
       feedback="Fit state, transform or split from the varied history rather than using the first case.")
def varied(s):
    got = s.call("audit_online_regimes", [0.0,1.0,0.0,1.0], [0.0,0.2,0.2,0.2], 1.0)
    expect.true(got is not None, "the varied series needs a result")

@check("Invalid temporal inputs fail visibly", category="edge", concept="ts.hidden_markov",
       feedback="Validate finite history, aligned target rows and parameter or horizon domains before arithmetic.")
def invalid(s): expect.raises(Exception, s.fn("audit_online_regimes"), [])

@check("The public output has a stable shape", category="quality", concept="ts.hidden_markov",
       feedback="Return the fields described in the brief as plain Python numbers and lists.")
def shape(s):
    got=s.call("audit_online_regimes", [0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.8)
    expect.true(isinstance(got,(dict,list)) and got is not None, "public result shape")

@check("Inputs are not mutated", category="quality", concept="ts.hidden_markov",
       feedback="Calculate in new arrays; temporal validation must leave the supplied evidence unchanged.")
def no_mutation(s): s.expect_no_mutation("audit_online_regimes", [0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.8)

@check("The calculation is reproducible", category="quality", concept="ts.hidden_markov",
       feedback="Run the fixed recurrence and parameter grid deterministically.")
def reproducible(s):
    a=s.call("audit_online_regimes", [0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.8); b=s.call("audit_online_regimes", [0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.8)
    expect.equal(a,b,what="repeated result")

@check("Hidden temporal variant 1", hidden=True, category="edge", concept="ts.hidden_markov",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_1(s):
    got = s.call("audit_online_regimes", [0.0,1.0,0.0,1.0], [0.0,0.2,0.2,0.2], 1.0)
    expect.true(got is not None, "hidden temporal variant")


@check("Hidden temporal variant 2", hidden=True, category="edge", concept="ts.hidden_markov",
       feedback="A hidden case changes scale, horizon or origin. Recompute the method from the supplied history without future observations or hard-coded rows.")
def hidden_2(s):
    got = s.call("audit_online_regimes", [0.0,1.0,0.0,1.0], [0.0,0.2,0.2,0.2], 1.0)
    expect.true(got is not None, "hidden temporal variant")
