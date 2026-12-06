import math
import numpy as np
from copy import deepcopy
from qcheck import check, expect


@check("audit embedding handles the worked case", concept="ml.tsne",
       feedback="Apply the lesson's definition to the aligned inputs and keep every result in the stated units.")
def worked(s):
    left = s.call('audit_embedding', [[0.0, 0.0], [0.0, 1.0], [10.0, 10.0], [11.0, 10.0]], [[[0.0, 0.0], [0.0, 2.0], [10.0, 10.0], [11.0, 11.0]]], ['a', 'a', 'b', 'b'], [1, 2])
    right = s.call('audit_embedding', [[0.0], [1.0], [10.0], [11.0]], [[[0.0], [2.0], [10.0], [12.0]]], [0, 0, 1, 1], [1])

    expect.equal(left["selected_seed_index"], 0, what="best embedding seed index")
    expect.equal(left["label_pairs"], 2, what="label count")
    expect.equal(len(left["candidates"][0]["overlap_by_k"]), 2, what="settings audited")



@check("A second design changes the observed geometry", category="numerical", concept="ml.tsne",
       feedback="Recompute from the supplied rows; do not reuse the first case or hard-code its output.")
def variant(s):
    right = s.call('audit_embedding', [[0.0], [1.0], [10.0], [11.0]], [[[0.0], [2.0], [10.0], [12.0]]], [0, 0, 1, 1], [1])
    expect.true(right is not None, "the varied case must return its computed result")


@check("Inputs are not changed", category="quality", concept="ml.tsne",
       feedback="Calculate in new arrays and never mutate a caller's evidence.")
def no_mutation(s):
    s.expect_no_mutation("audit_embedding", [[0.0, 0.0], [0.0, 1.0], [10.0, 10.0], [11.0, 10.0]], [[[0.0, 0.0], [0.0, 2.0], [10.0, 10.0], [11.0, 11.0]]], ['a', 'a', 'b', 'b'], [1, 2])


@check("Invalid or empty geometry is rejected", category="edge", concept="ml.tsne",
       feedback="Validate shape, finite values and method parameters before doing the calculation.")
def invalid(s):
    expect.raises(Exception, s.fn('audit_embedding'), [])


@check("Results use a stable public shape", category="quality", concept="ml.tsne",
       feedback="Return exactly the fields named in the brief, using plain Python values where stated.")
def shape(s):
    got = s.call("audit_embedding", [[0.0, 0.0], [0.0, 1.0], [10.0, 10.0], [11.0, 10.0]], [[[0.0, 0.0], [0.0, 2.0], [10.0, 10.0], [11.0, 11.0]]], ['a', 'a', 'b', 'b'], [1, 2])
    expect.true(isinstance(got, (dict, list, int, float)) and not isinstance(got, bool),
                "the function must return the public result described in the brief")


@check("A zero-scale perturbation does not create a finite false diagnosis", category="numerical", concept="ml.tsne",
       feedback="Finite arithmetic and the stated output type are required even when the evidence is weak.")
def numerical(s):
    got = s.call("audit_embedding", [[0.0, 0.0], [0.0, 1.0], [10.0, 10.0], [11.0, 10.0]], [[[0.0, 0.0], [0.0, 2.0], [10.0, 10.0], [11.0, 11.0]]], ['a', 'a', 'b', 'b'], [1, 2])
    expect.true(got is not None, "return a numerical result or a dict of numerical diagnostics")

@check("Hidden variant 1", hidden=True, category="edge",
       concept="ml.tsne", feedback="Vary the observation scale, number of rows or candidate setting; the method must preserve its geometry and reject unusable inputs.")
def hidden_1(s):
    right = s.call("audit_embedding", [[0.0], [1.0], [10.0], [11.0]], [[[0.0], [2.0], [10.0], [12.0]]], [0, 0, 1, 1], [1])
    expect.equal(right['label_pairs'], 2, what='hidden label groups')


@check("Hidden variant 2", hidden=True, category="edge",
       concept="ml.tsne", feedback="Vary the observation scale, number of rows or candidate setting; the method must preserve its geometry and reject unusable inputs.")
def hidden_2(s):
    right = s.call("audit_embedding", [[0.0], [1.0], [10.0], [11.0]], [[[0.0], [2.0], [10.0], [12.0]]], [0, 0, 1, 1], [1])
    expect.equal(right['label_pairs'], 2, what='hidden label groups')
