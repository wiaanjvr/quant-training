import numpy as np

from qcheck import check, expect, short


def reference(wp, wb, rp, rb):
    wp, wb, rp, rb = [np.asarray(x, dtype=float) for x in (wp, wb, rp, rb)]
    total = float(wb @ rb)
    gap = wp - wb
    difference = rp - rb
    return {
        "allocation": float(np.sum(gap * (rb - total))),
        "selection": float(np.sum(wb * difference)),
        "interaction": float(np.sum(gap * difference)),
    }


def result(s, wp, wb, rp, rb, label):
    got = s.call("quick_brinson", wp, wb, rp, rb)
    expected = reference(wp, wb, rp, rb)
    expect.true(isinstance(got, dict) and set(got) == set(expected),
                f"`quick_brinson({label})` should return allocation, selection and interaction; it returned {short(got)}.")
    for key in expected:
        expect.close(got[key], expected[key], kind="closed_form", what=f"quick_brinson({label}) {key}")
    expect.close(sum(got.values()), float(np.asarray(wp) @ np.asarray(rp) - np.asarray(wb) @ np.asarray(rb)),
                 kind="closed_form", what=f"quick_brinson({label}) reconciliation")
    return got


@check("The foundation's three lines", concept="port.brinson_attribution",
       feedback="The benchmark total is 0.015. Allocation sums to 0.003, selection cancels to zero, and interaction sums "
       "to 0.002.")
def foundation(s):
    got = result(s, [0.6, 0.4], [0.5, 0.5], [0.04, -0.01], [0.03, 0.0], "the foundation")
    expect.close(got["allocation"], 0.003, tol=1e-12, what="foundation allocation")
    expect.close(got["selection"], 0.0, tol=1e-12, what="foundation selection")
    expect.close(got["interaction"], 0.002, tol=1e-12, what="foundation interaction")


@check("Any number of matching sector arrays", category="edge", concept="port.brinson_attribution",
       feedback="Keep every sector's values aligned by position and apply the formulas element by element before summing.")
def other_sectors(s):
    result(s, [0.20, 0.35, 0.45], [0.30, 0.30, 0.40], [0.06, -0.01, 0.03], [0.04, -0.02, 0.01],
           "a hidden three-sector portfolio")


@check("No allocation when weights match", category="edge", concept="port.brinson_attribution",
       feedback="Allocation and interaction need a weight gap. At benchmark weights, only selection can explain the "
       "active return.")
def equal_weights(s):
    got = result(s, np.array([0.4, 0.6]), np.array([0.4, 0.6]), np.array([0.05, 0.01]), np.array([0.03, 0.02]),
                 "benchmark-weighted portfolio")
    expect.close(got["allocation"], 0.0, tol=0, what="allocation at benchmark weights")
    expect.close(got["interaction"], 0.0, tol=0, what="interaction at benchmark weights")


@check("The caller's arrays are unchanged", category="quality", concept="port.brinson_attribution",
       feedback="Convert inputs to new arrays before doing arithmetic; do not overwrite a sector's weight or return.")
def no_mutation(s):
    s.expect_no_mutation("quick_brinson", np.array([0.6, 0.4]), np.array([0.5, 0.5]),
                         np.array([0.04, -0.01]), np.array([0.03, 0.0]))
