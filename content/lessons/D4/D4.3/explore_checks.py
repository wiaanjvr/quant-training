import numpy as np
from qcheck import check, expect

@check("Use a radius matching the close pair", id="e1", concept="ml.dbscan")
def parameter(s): expect.equal(s.var("parameter"), 0.3, what="parameter")
@check("Recalculate density", id="e2", concept="ml.dbscan")
def result(s): expect.equal(s.var("result"), [2, 2, 1], what="result")
@check("Show density sensitivity", id="e3", concept="ml.gmm")
def sensitivity(s): expect.true(s.var("sensitivity") != s.var("result"), "Try a much wider radius.")
@check("Keep ambiguity visible", id="e4", concept="ml.em_algorithm")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 4, "Say what noise cannot prove.")
