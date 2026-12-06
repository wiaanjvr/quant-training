import numpy as np
from qcheck import check, expect

@check("Retain one statistical factor", id="e1", concept="ml.pca_pipeline")
def parameter(s): expect.equal(s.var("parameter"), 1, what="parameter")
@check("Compute reconstruction error", id="e2", concept="ml.reconstruction_error")
def result(s): expect.true(s.var("result") > 0.0, "One component should leave residual error in a non-linear cloud.")
@check("Compare component counts", id="e3", concept="ml.statistical_factors")
def sensitivity(s): expect.close(s.var("sensitivity"), 0.0, tol=1e-10, what="sensitivity")
@check("Do not over-name factors", id="e4", concept="ml.pca_pipeline")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 4, "State what explained variance cannot prove.")
