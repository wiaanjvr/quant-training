from qcheck import check, expect

@check("Use the intended temporal parameter", id="e1", concept="ts.stationarity")
def parameter(s): expect.equal(s.var("parameter"), 2, what="parameter")

@check("Recompute the named method", id="e2", concept="ts.stationarity")
def result(s): expect.equal(s.var("result"), [4.0, 0.0, 1.0, 4.0], what="result")

@check("Compare a second setting", id="e3", concept="ts.differencing")
def sensitivity(s):
    expect.true(s.var("sensitivity") is not None, "compute a second valid result")
    expect.true(s.var("sensitivity") != s.var("result"), "change the parameter for the sensitivity result")

@check("State a forecast limitation", id="e4", concept="ts.decomposition")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 5, "state a method-specific limit")
