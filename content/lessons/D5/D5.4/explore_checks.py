from qcheck import check, expect

@check("Use the intended temporal parameter", id="e1", concept="ts.exponential_smoothing")
def parameter(s): expect.equal(s.var("parameter"), 0.5, what="parameter")

@check("Recompute the named method", id="e2", concept="ts.exponential_smoothing")
def result(s): expect.equal(s.var("result"), 13.0, what="result")

@check("Compare a second setting", id="e3", concept="ts.forecast_intervals")
def sensitivity(s):
    expect.true(s.var("sensitivity") is not None, "compute a second valid result")
    expect.true(s.var("sensitivity") != s.var("result"), "change the parameter for the sensitivity result")

@check("State a forecast limitation", id="e4", concept="ts.exponential_smoothing")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 5, "state a method-specific limit")
