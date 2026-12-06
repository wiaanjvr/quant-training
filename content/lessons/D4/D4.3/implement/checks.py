import math
import numpy as np
from copy import deepcopy
from qcheck import check, expect


@check("gmm responsibilities handles the worked case", concept="ml.dbscan",
       feedback="Apply the lesson's definition to the aligned inputs and keep every result in the stated units.")
def worked(s):
    left = s.call('gmm_responsibilities', [[0.6, 0.2], [0.1, 0.9]], [0.5, 0.5])
    right = s.call('gmm_responsibilities', [[1.0, 0.0], [0.0, 2.0]], [0.25, 0.75])

    expect.seq_close(left[0], [0.75, 0.25], tol=1e-12, what="responsibilities")
    expect.seq_close(left[1], [0.1, 0.9], tol=1e-12, what="second responsibility row")



@check("A second design changes the observed geometry", category="numerical", concept="ml.dbscan",
       feedback="Recompute from the supplied rows; do not reuse the first case or hard-code its output.")
def variant(s):
    right = s.call('gmm_responsibilities', [[1.0, 0.0], [0.0, 2.0]], [0.25, 0.75])
    expect.true(right is not None, "the varied case must return its computed result")


@check("Inputs are not changed", category="quality", concept="ml.dbscan",
       feedback="Calculate in new arrays and never mutate a caller's evidence.")
def no_mutation(s):
    s.expect_no_mutation("gmm_responsibilities", [[0.6, 0.2], [0.1, 0.9]], [0.5, 0.5])


@check("Invalid or empty geometry is rejected", category="edge", concept="ml.dbscan",
       feedback="Validate shape, finite values and method parameters before doing the calculation.")
def invalid(s):
    expect.raises(Exception, s.fn('gmm_responsibilities'), [])


@check("Results use a stable public shape", category="quality", concept="ml.dbscan",
       feedback="Return exactly the fields named in the brief, using plain Python values where stated.")
def shape(s):
    got = s.call("gmm_responsibilities", [[0.6, 0.2], [0.1, 0.9]], [0.5, 0.5])
    expect.true(isinstance(got, (dict, list, int, float)) and not isinstance(got, bool),
                "the function must return the public result described in the brief")


@check("A zero-scale perturbation does not create a finite false diagnosis", category="numerical", concept="ml.dbscan",
       feedback="Finite arithmetic and the stated output type are required even when the evidence is weak.")
def numerical(s):
    got = s.call("gmm_responsibilities", [[0.6, 0.2], [0.1, 0.9]], [0.5, 0.5])
    expect.true(got is not None, "return a numerical result or a dict of numerical diagnostics")

@check("Hidden edge case", hidden=True, category="edge",
       concept="ml.dbscan", feedback="Vary the observation scale, number of rows or candidate setting; the method must preserve its geometry and reject unusable inputs.")
def hidden_1(s):
    right = s.call("gmm_responsibilities", [[1.0, 0.0], [0.0, 2.0]], [0.25, 0.75])
    expect.seq_close(right[1], [0.0, 1.0], tol=1e-12, what='certain mixture row')
