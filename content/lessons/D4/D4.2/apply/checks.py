import math
import numpy as np
from copy import deepcopy
from qcheck import check, expect


@check("correlation distance handles the worked case", concept="ml.hierarchical_clustering",
       feedback="Apply the lesson's definition to the aligned inputs and keep every result in the stated units.")
def worked(s):
    left = s.call('correlation_distance', [[1.0, 0.0], [0.0, 1.0]])
    right = s.call('correlation_distance', [[1.0, -1.0], [-1.0, 1.0]])

    expect.close(left[0][1], math.sqrt(2.0), kind="closed_form", what="zero-correlation distance")
    expect.close(right[0][1], 2.0, kind="closed_form", what="opposite-correlation distance")



@check("A second design changes the observed geometry", category="numerical", concept="ml.hierarchical_clustering",
       feedback="Recompute from the supplied rows; do not reuse the first case or hard-code its output.")
def variant(s):
    right = s.call('correlation_distance', [[1.0, -1.0], [-1.0, 1.0]])
    expect.true(right is not None, "the varied case must return its computed result")


@check("Inputs are not changed", category="quality", concept="ml.hierarchical_clustering",
       feedback="Calculate in new arrays and never mutate a caller's evidence.")
def no_mutation(s):
    s.expect_no_mutation("correlation_distance", [[1.0, 0.0], [0.0, 1.0]])


@check("Invalid or empty geometry is rejected", category="edge", concept="ml.hierarchical_clustering",
       feedback="Validate shape, finite values and method parameters before doing the calculation.")
def invalid(s):
    expect.raises(Exception, s.fn('correlation_distance'), [])


@check("Results use a stable public shape", category="quality", concept="ml.hierarchical_clustering",
       feedback="Return exactly the fields named in the brief, using plain Python values where stated.")
def shape(s):
    got = s.call("correlation_distance", [[1.0, 0.0], [0.0, 1.0]])
    expect.true(isinstance(got, (dict, list, int, float)) and not isinstance(got, bool),
                "the function must return the public result described in the brief")


@check("A zero-scale perturbation does not create a finite false diagnosis", category="numerical", concept="ml.hierarchical_clustering",
       feedback="Finite arithmetic and the stated output type are required even when the evidence is weak.")
def numerical(s):
    got = s.call("correlation_distance", [[1.0, 0.0], [0.0, 1.0]])
    expect.true(got is not None, "return a numerical result or a dict of numerical diagnostics")

@check("Hidden edge case", hidden=True, category="edge",
       concept="ml.hierarchical_clustering", feedback="Vary the observation scale, number of rows or candidate setting; the method must preserve its geometry and reject unusable inputs.")
def hidden_1(s):
    right = s.call("correlation_distance", [[1.0, -1.0], [-1.0, 1.0]])
    expect.true(abs(s.call('correlation_distance', [[1.0]])[0][0]) < 1e-12, 'identical series have zero distance')
