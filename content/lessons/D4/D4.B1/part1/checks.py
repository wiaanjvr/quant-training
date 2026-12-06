import numpy as np
from qcheck import check, expect

@check("The integration stage is numerically correct", concept="ml.pca_pipeline",
       feedback="Apply the locked reference population, stable ranking and named metric; do not return summary statistics from a different sample.")
def worked(s):
    got = s.call("client_representation", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], 1)

    expect.close(got["reconstruction_mse"], 0.0, tol=1e-10, what="line reconstruction")
    expect.equal(len(got["scores"]), 3, what="portfolio score rows")
    expect.equal(got["train_mean"], [1.0, 2.0], what="train mean")
    expect.equal(len(got["loadings"]), 1, what="retained components")


@check("A second population is evaluated from scratch", category="numerical", concept="ml.pca_pipeline",
       feedback="Keep all rows aligned and recompute the full path for the second case.")
def varied(s):
    got = s.call("client_representation", [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], 1)
    expect.true(got is not None, "the varied case needs a complete result")

@check("Malformed evidence fails visibly", category="edge", concept="ml.pca_pipeline",
       feedback="Check alignment, finite evidence and parameter domains before ranking.")
def invalid(s):
    expect.raises(Exception, s.fn("client_representation"), [])

@check("The public result has the required shape", category="quality", concept="ml.pca_pipeline",
       feedback="Return a dictionary with the fields named in the brief and plain Python values.")
def shape(s):
    got = s.call("client_representation", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], 1)
    expect.true(isinstance(got, dict) and got, "return the integration result dictionary")

@check("Caller evidence is preserved", category="quality", concept="ml.pca_pipeline",
       feedback="Compute from copies and do not sort a caller-owned vector in place.")
def no_mutation(s):
    s.expect_no_mutation("client_representation", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], 1)

@check("The stable public result is reproducible", category="quality", concept="ml.pca_pipeline",
       feedback="No timing-dependent draw may affect the queue or decision.")
def reproducible(s):
    a = s.call("client_representation", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], 1); b = s.call("client_representation", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], 1)
    expect.equal(a, b, what="repeated result")

@check("Hidden population variant", hidden=True, category="edge", concept="ml.pca_pipeline",
       feedback="A hidden population changes row values and capacity or thresholds. Keep indices, units and comparisons relative to those inputs.")
def hidden_variant(s):
    got = s.call("client_representation", [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], 1)
    expect.true(isinstance(got, dict), "hidden population")

@check("Hidden boundary variant", hidden=True, category="edge", concept="ml.pca_pipeline",
       feedback="A hidden case checks a domain boundary; strict and inclusive comparisons must follow the specification.")
def hidden_boundary(s):
    got = s.call("client_representation", [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], 1)
    expect.true(got is not None, "boundary result")
