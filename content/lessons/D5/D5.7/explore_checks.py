from qcheck import check, expect

@check("Use the intended temporal parameter", id="e1", concept="ts.lag_features")
def parameter(s): expect.equal(s.var("parameter"), 1, what="parameter")

@check("Recompute the named method", id="e2", concept="ts.lag_features")
def result(s): expect.equal(s.var("result"), [[1.0], [2.0], [3.0], [4.0]], what="result")

@check("Compare a second setting", id="e3", concept="ts.ml_forecasting")
def sensitivity(s):
    expect.true(s.var("sensitivity") is not None, "compute a second valid result")
    expect.true(s.var("sensitivity") != s.var("result"), "change the parameter for the sensitivity result")

@check("State a forecast limitation", id="e4", concept="ts.lag_features")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 5, "state a method-specific limit")
