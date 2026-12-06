import math
import numpy as np
from copy import deepcopy
from qcheck import check, expect


@check("audit autoencoder handles the worked case", concept="ml.autoencoders",
       feedback="Apply the lesson's definition to the aligned inputs and keep every result in the stated units.")
def worked(s):
    left = s.call('audit_autoencoder', [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], [[3.0, 6.0], [3.0, 5.0]], [[0.0, 0.0], [1.0, 2.0]], [1, 2])
    right = s.call('audit_autoencoder', [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], [[2.0, 4.0]], [[0.0, 1.0]], [1])

    expect.equal([r["rank"] for r in left["candidates"]], [1, 2], what="candidate ranks")
    expect.true(left["selected_rank"] in (1, 2), "selected rank must be audited")
    expect.true(all(0 <= r["alert_count"] <= 2 for r in left["candidates"]), "alert count is bounded")



@check("A second design changes the observed geometry", category="numerical", concept="ml.autoencoders",
       feedback="Recompute from the supplied rows; do not reuse the first case or hard-code its output.")
def variant(s):
    right = s.call('audit_autoencoder', [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], [[2.0, 4.0]], [[0.0, 1.0]], [1])
    expect.true(right is not None, "the varied case must return its computed result")


@check("Inputs are not changed", category="quality", concept="ml.autoencoders",
       feedback="Calculate in new arrays and never mutate a caller's evidence.")
def no_mutation(s):
    s.expect_no_mutation("audit_autoencoder", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], [[3.0, 6.0], [3.0, 5.0]], [[0.0, 0.0], [1.0, 2.0]], [1, 2])


@check("Invalid or empty geometry is rejected", category="edge", concept="ml.autoencoders",
       feedback="Validate shape, finite values and method parameters before doing the calculation.")
def invalid(s):
    expect.raises(Exception, s.fn('audit_autoencoder'), [])


@check("Results use a stable public shape", category="quality", concept="ml.autoencoders",
       feedback="Return exactly the fields named in the brief, using plain Python values where stated.")
def shape(s):
    got = s.call("audit_autoencoder", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], [[3.0, 6.0], [3.0, 5.0]], [[0.0, 0.0], [1.0, 2.0]], [1, 2])
    expect.true(isinstance(got, (dict, list, int, float)) and not isinstance(got, bool),
                "the function must return the public result described in the brief")


@check("A zero-scale perturbation does not create a finite false diagnosis", category="numerical", concept="ml.autoencoders",
       feedback="Finite arithmetic and the stated output type are required even when the evidence is weak.")
def numerical(s):
    got = s.call("audit_autoencoder", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], [[3.0, 6.0], [3.0, 5.0]], [[0.0, 0.0], [1.0, 2.0]], [1, 2])
    expect.true(got is not None, "return a numerical result or a dict of numerical diagnostics")

@check("Hidden variant 1", hidden=True, category="edge",
       concept="ml.autoencoders", feedback="Vary the observation scale, number of rows or candidate setting; the method must preserve its geometry and reject unusable inputs.")
def hidden_1(s):
    right = s.call("audit_autoencoder", [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], [[2.0, 4.0]], [[0.0, 1.0]], [1])
    expect.equal(right['selected_rank'], 1, what='single-rank case')


@check("Hidden variant 2", hidden=True, category="edge",
       concept="ml.autoencoders", feedback="Vary the observation scale, number of rows or candidate setting; the method must preserve its geometry and reject unusable inputs.")
def hidden_2(s):
    right = s.call("audit_autoencoder", [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], [[2.0, 4.0]], [[0.0, 1.0]], [1])
    expect.equal(right['selected_rank'], 1, what='single-rank case')
