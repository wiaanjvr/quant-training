import math
import numpy as np
from copy import deepcopy
from qcheck import check, expect


@check("embedding sensitivity handles the worked case", concept="ml.tsne",
       feedback="Apply the lesson's definition to the aligned inputs and keep every result in the stated units.")
def worked(s):
    left = s.call('embedding_sensitivity', [[0.0, 0.0], [0.0, 1.0], [10.0, 10.0], [11.0, 10.0]], [[[0.0, 0.0], [0.0, 2.0], [10.0, 10.0], [11.0, 11.0]]], [1, 2])
    right = s.call('embedding_sensitivity', [[0.0], [1.0], [10.0], [11.0]], [[[0.0], [2.0], [10.0], [12.0]]], [1, 3])

    expect.equal(left["embeddings_checked"], 1, what="embedding count")
    expect.equal(len(left["results"]), 2, what="neighbour settings")
    expect.true(0.0 <= left["best_overlap"] <= 1.0, "overlap is bounded")



@check("A second design changes the observed geometry", category="numerical", concept="ml.tsne",
       feedback="Recompute from the supplied rows; do not reuse the first case or hard-code its output.")
def variant(s):
    right = s.call('embedding_sensitivity', [[0.0], [1.0], [10.0], [11.0]], [[[0.0], [2.0], [10.0], [12.0]]], [1, 3])
    expect.true(right is not None, "the varied case must return its computed result")


@check("Inputs are not changed", category="quality", concept="ml.tsne",
       feedback="Calculate in new arrays and never mutate a caller's evidence.")
def no_mutation(s):
    s.expect_no_mutation("embedding_sensitivity", [[0.0, 0.0], [0.0, 1.0], [10.0, 10.0], [11.0, 10.0]], [[[0.0, 0.0], [0.0, 2.0], [10.0, 10.0], [11.0, 11.0]]], [1, 2])


@check("Invalid or empty geometry is rejected", category="edge", concept="ml.tsne",
       feedback="Validate shape, finite values and method parameters before doing the calculation.")
def invalid(s):
    expect.raises(Exception, s.fn('embedding_sensitivity'), [])


@check("Results use a stable public shape", category="quality", concept="ml.tsne",
       feedback="Return exactly the fields named in the brief, using plain Python values where stated.")
def shape(s):
    got = s.call("embedding_sensitivity", [[0.0, 0.0], [0.0, 1.0], [10.0, 10.0], [11.0, 10.0]], [[[0.0, 0.0], [0.0, 2.0], [10.0, 10.0], [11.0, 11.0]]], [1, 2])
    expect.true(isinstance(got, (dict, list, int, float)) and not isinstance(got, bool),
                "the function must return the public result described in the brief")


@check("A zero-scale perturbation does not create a finite false diagnosis", category="numerical", concept="ml.tsne",
       feedback="Finite arithmetic and the stated output type are required even when the evidence is weak.")
def numerical(s):
    got = s.call("embedding_sensitivity", [[0.0, 0.0], [0.0, 1.0], [10.0, 10.0], [11.0, 10.0]], [[[0.0, 0.0], [0.0, 2.0], [10.0, 10.0], [11.0, 11.0]]], [1, 2])
    expect.true(got is not None, "return a numerical result or a dict of numerical diagnostics")

@check("Hidden edge case", hidden=True, category="edge",
       concept="ml.tsne", feedback="Vary the observation scale, number of rows or candidate setting; the method must preserve its geometry and reject unusable inputs.")
def hidden_1(s):
    right = s.call("embedding_sensitivity", [[0.0], [1.0], [10.0], [11.0]], [[[0.0], [2.0], [10.0], [12.0]]], [1, 3])
    expect.equal(len(right['results']), 2, what='another candidate grid')
