import numpy as np
from qcheck import check, expect

@check("Use two centroids", id="e1", concept="ml.choosing_k")
def parameter(s): expect.equal(s.var("parameter"), 2, what="parameter")
@check("The k-means assignment is recomputed", id="e2", concept="ml.kmeans")
def result(s): expect.equal(s.var("result"), [0, 0, 1, 1], what="result")
@check("Explore a second setting", id="e3", concept="ml.cluster_validation")
def sensitivity(s): expect.true(s.var("sensitivity") != s.var("result"), "Try k=1 for the sensitivity result.")
@check("State the interpretive boundary", id="e4", concept="ml.cluster_validation")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 4, "Name what K-means cannot prove.")
