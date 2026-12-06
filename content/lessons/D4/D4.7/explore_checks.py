import numpy as np
from qcheck import check, expect

@check("Use the low-rank decoder", id="e1", concept="ml.linear_autoencoder_pca")
def parameter(s): expect.equal(s.var("parameter"), 1, what="parameter")
@check("Compute reconstruction error", id="e2", concept="ml.reconstruction_error")
def result(s): expect.true(max(s.var("result")) > 1e-10, "A one-dimensional code should leave a residual on the bent cloud.")
@check("Compare a second rank", id="e3", concept="ml.autoencoders")
def sensitivity(s): expect.true(max(s.var("sensitivity")) < 1e-10, "Two components should reconstruct the three rows.")
@check("State the bottleneck caveat", id="e4", concept="ml.autoencoders")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 4, "Reconstruction error depends on the normal training population.")
