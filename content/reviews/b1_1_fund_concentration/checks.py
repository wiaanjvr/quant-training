import numpy as np

from qcheck import check, expect

FUND = np.array([0.22, 0.18, 0.15, 0.12, 0.10, 0.08, 0.06, 0.05, 0.04])
INDEX = np.array([0.10, 0.12, 0.08, 0.11, 0.09, 0.15, 0.13, 0.12, 0.10])


@check(
    "effective_holdings: n equal weights count as n, and a concentrated fund as fewer",
    concept="la.vectors",
    feedback="One over the sum of the squared weights: the squared Euclidean length of the weight vector, "
    "inverted. Equal weights of 1/n give exactly n.",
)
def effective(s):
    expect.close(s.call("effective_holdings", np.full(20, 0.05)), 20.0, kind="closed_form", what="effective_holdings(np.full(20, 0.05))")
    expect.close(s.call("effective_holdings", FUND), 1 / float(np.sum(FUND**2)), kind="closed_form", what="effective_holdings(fund)")
    expect.close(s.call("effective_holdings", [1.0]), 1.0, kind="closed_form", what="effective_holdings([1.0])")


@check(
    "active_share: Halberd against the index",
    concept="la.vectors",
    feedback="Take the difference between the two vectors, entry by entry; add up the absolute values (the "
    "1-norm); halve it. Without the half, every overweight is counted twice, once as itself and once as the "
    "underweight that pays for it.",
)
def halberd(s):
    expect.close(s.call("active_share", FUND, INDEX), 0.27, kind="closed_form", what="active_share(fund, index)")


@check(
    "active_share: 0 for a copy, 1 for no overlap",
    category="edge",
    concept="la.vectors",
    feedback="A fund identical to its benchmark has no active share; a fund holding none of the benchmark's "
    "names has an active share of exactly one. Squaring the differences, or forgetting the absolute value, "
    "breaks one end or the other.",
)
def ends(s):
    expect.close(s.call("active_share", INDEX, INDEX), 0.0, kind="closed_form", what="active_share(index, index)")
    expect.close(s.call("active_share", [0.5, 0.5, 0.0, 0.0], [0.0, 0.0, 0.3, 0.7]), 1.0, kind="closed_form",
                 what="active_share([0.5, 0.5, 0.0, 0.0], [0.0, 0.0, 0.3, 0.7])")


@check(
    "active_share refuses vectors of different lengths",
    category="edge",
    concept="la.vectors",
    feedback="Entry j of each vector must be the same name. Vectors of different lengths cannot be lined up, "
    "and NumPy may broadcast one against the other without complaint: compare the lengths and raise `ValueError`.",
)
def lengths(s):
    expect.raises(ValueError, s.fn("active_share"), [0.5, 0.5], [1.0], what="active_share([0.5, 0.5], [1.0])")
