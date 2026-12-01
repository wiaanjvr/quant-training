from itertools import product

import numpy as np

from qcheck import check, expect, short

TOBIAS = [0.04, 0.09, 0.06, 0.11, 0.05]
N = 200_000


def by_enumeration(probs):
    """P(at least one) for unconnected events, the long way: list every outcome, weigh it, and add up the
    weights of the outcomes that contain at least one event. Independent of the complement formula."""
    total = 0.0
    for outcome in product([False, True], repeat=len(probs)):
        weight = 1.0
        for happened, p in zip(outcome, probs):
            weight *= p if happened else 1 - p
        if any(outcome):
            total += weight
    return round(total, 12)


def bounds_of(s, probs):
    what = f"union_bounds({probs})"
    result = s.call("union_bounds", probs)
    try:
        lower, upper = result
    except (TypeError, ValueError):
        expect.true(False, f"`{what}` should return a tuple (lower, upper), but it returned {short(result)}.")
    return lower, upper, what


def simulated(s, probs, n, seed):
    what = f"simulate_cuts({probs}, {n}, rng)"
    cuts = s.call("simulate_cuts", probs, n, rng=np.random.default_rng(seed))
    expect.true(isinstance(cuts, np.ndarray),
                f"`{what}` should return a NumPy array, but it returned {short(cuts)}.")
    expect.true(cuts.shape == (n, len(probs)),
                f"`{what}` should have shape ({n}, {len(probs)}): one row per year, one column per holding. "
                f"It has shape {cuts.shape}.")
    expect.true(cuts.dtype == bool, f"`{what}` should hold True and False, but its dtype is {cuts.dtype}.")
    return cuts


@check("At least one of Tobias's five cuts: about 0.3057", concept="prob.complement_union",
       feedback="Adding the five probabilities counts a year with two cuts twice. Count the complement instead: "
       "the chance that none of them cuts, which for unconnected events is a product.")
def tobias_five(s):
    expect.close(s.call("prob_at_least_one", TOBIAS), by_enumeration(TOBIAS), kind="closed_form",
                 what=f"prob_at_least_one({TOBIAS})")


@check("A single holding, an impossible cut and a certain one", category="edge", concept="prob.sample_space",
       feedback="With one holding, at least one cut is that holding's cut. A probability of 0 must change nothing, "
       "and a probability of 1 makes at least one event certain.")
def special_cases(s):
    expect.close(s.call("prob_at_least_one", [0.2]), 0.2, kind="closed_form", what="prob_at_least_one([0.2])")
    expect.close(s.call("prob_at_least_one", [0.0, 0.0]), 0.0, kind="closed_form",
                 what="prob_at_least_one([0.0, 0.0])")
    expect.close(s.call("prob_at_least_one", [0.3, 1.0]), 1.0, kind="closed_form",
                 what="prob_at_least_one([0.3, 1.0])")
    expect.close(s.call("prob_at_least_one", np.array(TOBIAS)), by_enumeration(TOBIAS), kind="closed_form",
                 what="prob_at_least_one(np.array(TOBIAS))")


@check("The bounds for Tobias's five are 0.11 and 0.35", concept="prob.complement_union",
       feedback="The union contains every single event, so it is at least as likely as the most likely one. "
       "Overlaps can only shrink a union, so it is at most the sum of the probabilities.")
def tobias_bounds(s):
    lower, upper, what = bounds_of(s, TOBIAS)
    expect.close(lower, max(TOBIAS), kind="closed_form", what=f"{what}[0]")
    expect.close(upper, sum(TOBIAS), kind="closed_form", what=f"{what}[1]")


@check("The upper bound never exceeds 1", category="edge", concept="prob.sample_space",
       feedback="No event can be more likely than the whole sample space, whose probability is 1. When the "
       "probabilities add up to more than 1, the sum is no longer a bound that tells you anything.")
def capped(s):
    lower, upper, what = bounds_of(s, [0.5, 0.4, 0.3])
    expect.close(lower, 0.5, kind="closed_form", what=f"{what}[0]")
    expect.close(upper, 1.0, kind="closed_form", what=f"{what}[1]")


@check("The unconnected answer always lies inside the bounds", category="numerical", concept="prob.complement_union",
       feedback="Independence is one possible connection between the events, so its answer must lie between the "
       "bounds. If it does not, one of the two functions is computing something else.")
def inside(s):
    for probs in ([0.3], [0.02, 0.5], [0.25, 0.25, 0.25, 0.25], [0.9, 0.8], [0.01] * 12):
        exact = s.call("prob_at_least_one", probs)
        lower, upper, what = bounds_of(s, probs)
        expect.true(lower - 1e-12 <= exact <= upper + 1e-12,
                    f"For {probs}, prob_at_least_one gave {exact:.6f}, outside `{what}` = ({lower:.6f}, {upper:.6f}).")


@check("simulate_cuts: one row per year and one column per holding", concept="prob.simulation",
       feedback="Return the comparison itself, an array of True and False with shape (n, number of holdings). "
       "Rows are simulated years and columns are holdings, in the order of `probs`.")
def sim_shape(s):
    simulated(s, TOBIAS, 1000, 20261202)
    simulated(s, [0.5], 7, 20261202)


@check("The same seed reproduces the simulation, and nothing comes from global random state",
       concept="se.reproducibility",
       feedback="Draw every number from the `rng` you are given (`rng.random`). `np.random.random` and "
       "`random.random` use hidden global state, so a seed passed in would not reproduce the result.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulate_cuts"),
                "`simulate_cuts` draws from global random state (`np.random....` or `random....`) instead of `rng`.")
    s.expect_reproducible("simulate_cuts", TOBIAS, 500)


@check("Each holding cuts at its own rate in the simulation", category="numerical", concept="prob.simulation",
       feedback="A uniform draw on [0, 1) is below p with probability p. Each column must use its own holding's "
       "probability, in the order given, and the columns must not be shuffled or reversed.")
def column_rates(s):
    cuts = simulated(s, TOBIAS, N, 20261203)
    for i, p in enumerate(TOBIAS):
        expect.estimate(cuts[:, i].mean(), p, np.sqrt(p * (1 - p) / N),
                        what=f"simulate_cuts(TOBIAS, {N}, rng)[:, {i}].mean()")


@check("share_with_any counts rows with at least one True", concept="ds.numpy_indexing",
       feedback="Ask each row whether any entry is True (`any(axis=1)`), then take the share of rows for which "
       "the answer is yes. `all` asks a different question.")
def share_exact(s):
    cuts = np.array([[False, False], [True, False], [False, False], [True, True]])
    expect.close(s.call("share_with_any", cuts), 0.5, kind="closed_form", what="share_with_any(cuts)")
    expect.close(s.call("share_with_any", np.zeros((3, 4), dtype=bool)), 0.0, kind="closed_form",
                 what="share_with_any(an array with no True)")


@check("A large simulation agrees with the exact answer", category="numerical", concept="prob.simulation",
       feedback="The share of simulated years with at least one cut should land within a few tenths of a "
       "percentage point of the exact 0.3057. If the other simulation checks pass, look at how rows are counted.")
def agrees(s):
    cuts = simulated(s, TOBIAS, N, 20261204)
    truth = by_enumeration(TOBIAS)
    expect.estimate(s.call("share_with_any", cuts), truth, np.sqrt(truth * (1 - truth) / N),
                    what=f"share_with_any(simulate_cuts(TOBIAS, {N}, rng))")
