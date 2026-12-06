import numpy as np
from qcheck import check, expect

@check("The integration stage is numerically correct", concept="ml.autoencoders",
       feedback="Apply the locked reference population, stable ranking and named metric; do not return summary statistics from a different sample.")
def worked(s):
    got = s.call("anomaly_decision", [0.9, 0.8, 0.1], [0.1, 0.8, 0.9], [1, 0, 0], 2, 0.25)

    expect.equal(got["decision"], "deploy", what="deployment decision")
    expect.close(got["lift"], 0.5, kind="closed_form", what="locked lift")
    expect.true("not fraud evidence" in got["limitations"].lower(), "state the anomaly limitation")
    expect.equal(got["capacity"], 2, what="review capacity")


@check("A second population is evaluated from scratch", category="numerical", concept="ml.autoencoders",
       feedback="Keep all rows aligned and recompute the full path for the second case.")
def varied(s):
    got = s.call("anomaly_decision", [0.1, 0.9, 0.8], [0.8, 0.2, 0.1], [0, 1, 0], 1, 0.1)
    expect.true(got is not None, "the varied case needs a complete result")

@check("Malformed evidence fails visibly", category="edge", concept="ml.autoencoders",
       feedback="Check alignment, finite evidence and parameter domains before ranking.")
def invalid(s):
    expect.raises(Exception, s.fn("anomaly_decision"), [])

@check("The public result has the required shape", category="quality", concept="ml.autoencoders",
       feedback="Return a dictionary with the fields named in the brief and plain Python values.")
def shape(s):
    got = s.call("anomaly_decision", [0.9, 0.8, 0.1], [0.1, 0.8, 0.9], [1, 0, 0], 2, 0.25)
    expect.true(isinstance(got, dict) and got, "return the integration result dictionary")

@check("Caller evidence is preserved", category="quality", concept="ml.autoencoders",
       feedback="Compute from copies and do not sort a caller-owned vector in place.")
def no_mutation(s):
    s.expect_no_mutation("anomaly_decision", [0.9, 0.8, 0.1], [0.1, 0.8, 0.9], [1, 0, 0], 2, 0.25)

@check("The stable public result is reproducible", category="quality", concept="ml.autoencoders",
       feedback="No timing-dependent draw may affect the queue or decision.")
def reproducible(s):
    a = s.call("anomaly_decision", [0.9, 0.8, 0.1], [0.1, 0.8, 0.9], [1, 0, 0], 2, 0.25); b = s.call("anomaly_decision", [0.9, 0.8, 0.1], [0.1, 0.8, 0.9], [1, 0, 0], 2, 0.25)
    expect.equal(a, b, what="repeated result")

@check("Hidden population variant", hidden=True, category="edge", concept="ml.autoencoders",
       feedback="A hidden population changes row values and capacity or thresholds. Keep indices, units and comparisons relative to those inputs.")
def hidden_variant(s):
    got = s.call("anomaly_decision", [0.1, 0.9, 0.8], [0.8, 0.2, 0.1], [0, 1, 0], 1, 0.1)
    expect.true(isinstance(got, dict), "hidden population")

@check("Hidden boundary variant", hidden=True, category="edge", concept="ml.autoencoders",
       feedback="A hidden case checks a domain boundary; strict and inclusive comparisons must follow the specification.")
def hidden_boundary(s):
    got = s.call("anomaly_decision", [0.1, 0.9, 0.8], [0.8, 0.2, 0.1], [0, 1, 0], 1, 0.1)
    expect.true(got is not None, "boundary result")
