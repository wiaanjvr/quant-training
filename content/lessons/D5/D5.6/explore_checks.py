from qcheck import check, expect

@check("Use the intended temporal parameter", id="e1", concept="ts.garch")
def parameter(s): expect.equal(s.var("parameter"), 0.8, what="parameter")

@check("Recompute the named method", id="e2", concept="ts.garch")
def result(s): expect.equal(s.var("result"), 0.0004908, what="result")

@check("Compare a second setting", id="e3", concept="ts.vol_forecast_evaluation")
def sensitivity(s):
    expect.true(s.var("sensitivity") is not None, "compute a second valid result")
    expect.true(s.var("sensitivity") != s.var("result"), "change the parameter for the sensitivity result")

@check("State a forecast limitation", id="e4", concept="ts.arch_effects")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 5, "state a method-specific limit")
