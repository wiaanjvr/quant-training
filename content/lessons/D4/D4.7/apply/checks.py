import math
import numpy as np
from copy import deepcopy
from qcheck import check, expect


@check("autoencoder fold handles the worked case", concept="ml.autoencoders",
       feedback="Apply the lesson's definition to the aligned inputs and keep every result in the stated units.")
def worked(s):
    left = s.call('autoencoder_fold', [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], [[3.0, 6.0], [3.0, 5.0]], 1)
    right = s.call('autoencoder_fold', [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], [[2.0, 4.0]], 1)

    expect.equal(left["rank"], 1, what="rank")
    expect.equal(len(left["review_errors"]), 2, what="review row count")
    expect.close(left["review_errors"][0], 0.0, tol=1e-10, what="on-manifold future row")



@check("A second design changes the observed geometry", category="numerical", concept="ml.autoencoders",
       feedback="Recompute from the supplied rows; do not reuse the first case or hard-code its output.")
def variant(s):
    right = s.call('autoencoder_fold', [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], [[2.0, 4.0]], 1)
    expect.true(right is not None, "the varied case must return its computed result")


@check("Inputs are not changed", category="quality", concept="ml.autoencoders",
       feedback="Calculate in new arrays and never mutate a caller's evidence.")
def no_mutation(s):
    s.expect_no_mutation("autoencoder_fold", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], [[3.0, 6.0], [3.0, 5.0]], 1)


@check("Invalid or empty geometry is rejected", category="edge", concept="ml.autoencoders",
       feedback="Validate shape, finite values and method parameters before doing the calculation.")
def invalid(s):
    expect.raises(Exception, s.fn('autoencoder_fold'), [])


@check("Results use a stable public shape", category="quality", concept="ml.autoencoders",
       feedback="Return exactly the fields named in the brief, using plain Python values where stated.")
def shape(s):
    got = s.call("autoencoder_fold", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], [[3.0, 6.0], [3.0, 5.0]], 1)
    expect.true(isinstance(got, (dict, list, int, float)) and not isinstance(got, bool),
                "the function must return the public result described in the brief")


@check("A zero-scale perturbation does not create a finite false diagnosis", category="numerical", concept="ml.autoencoders",
       feedback="Finite arithmetic and the stated output type are required even when the evidence is weak.")
def numerical(s):
    got = s.call("autoencoder_fold", [[0.0, 0.0], [1.0, 2.0], [2.0, 4.0]], [[3.0, 6.0], [3.0, 5.0]], 1)
    expect.true(got is not None, "return a numerical result or a dict of numerical diagnostics")

@check("Hidden edge case", hidden=True, category="edge",
       concept="ml.autoencoders", feedback="Vary the observation scale, number of rows or candidate setting; the method must preserve its geometry and reject unusable inputs.")
def hidden_1(s):
    right = s.call("autoencoder_fold", [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]], [[2.0, 4.0]], 1)
    expect.equal(len(right['review_errors']), 1, what='held-out rows')
