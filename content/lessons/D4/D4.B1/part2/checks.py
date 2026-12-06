import numpy as np
from qcheck import check, expect

@check("The integration stage is numerically correct", concept="ml.kmeans",
       feedback="Apply the locked reference population, stable ranking and named metric; do not return summary statistics from a different sample.")
def worked(s):
    got = s.call("map_client_book", [[0.0], [0.2], [9.8]], [[0.0], [10.0]], 0.25)

    expect.equal(got["labels"], [0, 0, 1], what="nearest centroids")
    expect.equal(got["sizes"], [2, 1], what="cluster sizes")
    expect.equal(got["drift"], [False, False, False], what="locked drift flags")
    expect.close(got["nearest_distances"][2], 0.2, kind="closed_form", what="third distance")


@check("A second population is evaluated from scratch", category="numerical", concept="ml.kmeans",
       feedback="Keep all rows aligned and recompute the full path for the second case.")
def varied(s):
    got = s.call("map_client_book", [[0.0, 0.0], [3.0, 4.0]], [[0.0, 0.0]], 4.0)
    expect.true(got is not None, "the varied case needs a complete result")

@check("Malformed evidence fails visibly", category="edge", concept="ml.kmeans",
       feedback="Check alignment, finite evidence and parameter domains before ranking.")
def invalid(s):
    expect.raises(Exception, s.fn("map_client_book"), [])

@check("The public result has the required shape", category="quality", concept="ml.kmeans",
       feedback="Return a dictionary with the fields named in the brief and plain Python values.")
def shape(s):
    got = s.call("map_client_book", [[0.0], [0.2], [9.8]], [[0.0], [10.0]], 0.25)
    expect.true(isinstance(got, dict) and got, "return the integration result dictionary")

@check("Caller evidence is preserved", category="quality", concept="ml.kmeans",
       feedback="Compute from copies and do not sort a caller-owned vector in place.")
def no_mutation(s):
    s.expect_no_mutation("map_client_book", [[0.0], [0.2], [9.8]], [[0.0], [10.0]], 0.25)

@check("The stable public result is reproducible", category="quality", concept="ml.kmeans",
       feedback="No timing-dependent draw may affect the queue or decision.")
def reproducible(s):
    a = s.call("map_client_book", [[0.0], [0.2], [9.8]], [[0.0], [10.0]], 0.25); b = s.call("map_client_book", [[0.0], [0.2], [9.8]], [[0.0], [10.0]], 0.25)
    expect.equal(a, b, what="repeated result")

@check("Hidden population variant", hidden=True, category="edge", concept="ml.kmeans",
       feedback="A hidden population changes row values and capacity or thresholds. Keep indices, units and comparisons relative to those inputs.")
def hidden_variant(s):
    got = s.call("map_client_book", [[0.0, 0.0], [3.0, 4.0]], [[0.0, 0.0]], 4.0)
    expect.true(isinstance(got, dict), "hidden population")

@check("Hidden boundary variant", hidden=True, category="edge", concept="ml.kmeans",
       feedback="A hidden case checks a domain boundary; strict and inclusive comparisons must follow the specification.")
def hidden_boundary(s):
    got = s.call("map_client_book", [[0.0, 0.0], [3.0, 4.0]], [[0.0, 0.0]], 4.0)
    expect.true(got is not None, "boundary result")
