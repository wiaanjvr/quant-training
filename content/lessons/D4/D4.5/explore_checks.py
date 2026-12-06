import numpy as np
from qcheck import check, expect

@check("Use the two-neighbour audit", id="e1", concept="ml.tsne")
def parameter(s): expect.equal(s.var("parameter"), 2, what="parameter")
@check("Compute nearest neighbours", id="e2", concept="ml.umap")
def result(s): expect.equal(s.var("result"), [[1, 2], [0, 2], [3, 1], [2, 1]], what="result")
@check("Change the neighbourhood", id="e3", concept="ml.embedding_caveats")
def sensitivity(s): expect.true(s.var("sensitivity") != s.var("result"), "Use a different number of neighbours.")
@check("State the embedding caveat", id="e4", concept="ml.embedding_caveats")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 4, "Distances in the picture are not original distances.")
