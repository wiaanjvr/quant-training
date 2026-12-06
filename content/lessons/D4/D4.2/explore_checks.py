import numpy as np
from qcheck import check, expect

@check("Cut at a visible merge", id="e1", concept="ml.dendrograms")
def parameter(s): expect.equal(s.var("parameter"), 0.3, what="parameter")
@check("The cut produces a hierarchy", id="e2", concept="ml.hierarchical_clustering")
def result(s): expect.equal(s.var("result"), [[True, True, False], [True, True, False], [False, False, True]], what="result")
@check("Compare another cut", id="e3", concept="ml.correlation_distance")
def sensitivity(s): expect.true(s.var("sensitivity") != s.var("result"), "Use a second cut to show sensitivity.")
@check("State the caveat", id="e4", concept="ml.correlation_distance")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 4, "Explain that the tree is not causation.")
