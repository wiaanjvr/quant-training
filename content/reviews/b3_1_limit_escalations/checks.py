from itertools import product

import numpy as np

from qcheck import check, expect, short

LIMITS = [0.10, 0.06, 0.15]
N = 200_000


def exact_two_or_more(probs):
    """P(at least two events) for unconnected events, by weighing every outcome."""
    total = 0.0
    for outcome in product([False, True], repeat=len(probs)):
        weight = np.prod([p if hit else 1 - p for hit, p in zip(outcome, probs)])
        if sum(outcome) >= 2:
            total += weight
    return float(total)


def simulated(s, n, seed):
    what = f"simulate_breaches(LIMITS, {n}, rng)"
    b = s.call("simulate_breaches", LIMITS, n, rng=np.random.default_rng(seed))
    expect.true(isinstance(b, np.ndarray) and b.shape == (n, 3) and b.dtype == bool,
                f"`{what}` should be a boolean NumPy array of shape ({n}, 3), but it is {short(b)}.")
    return b, what


@check("Reproducible from rng, nothing from global random state, and the right shape", concept="prob.simulation",
       feedback="Draw only from the `rng` you are given and return the comparison itself: an (n, k) array of True "
       "and False, one row per day.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulate_breaches"),
                "`simulate_breaches` draws from global random state instead of `rng`.")
    simulated(s, 100, 20261202)
    s.expect_reproducible("simulate_breaches", LIMITS, 500)


@check("escalation_share counts rows with two or more breaches", concept="prob.simulation",
       feedback="Count the True values in each row, then take the share of rows whose count is at least 2.")
def counts(s):
    b = np.array([[True, True, False], [True, False, False], [False, False, False], [True, True, True]])
    expect.close(s.call("escalation_share", b), 0.5, kind="closed_form", what="escalation_share(breaches)")


@check("Each limit is breached at its own rate, and escalations match the exact chance", category="numerical",
       concept="prob.simulation",
       feedback="Each column must be True with its own probability, independently of the others. If the columns "
       "are right and the escalation share is not, check that you count rows with two or more, not exactly two.")
def rates(s):
    b, what = simulated(s, N, 20261203)
    for i, p in enumerate(LIMITS):
        expect.estimate(b[:, i].mean(), p, np.sqrt(p * (1 - p) / N), what=f"{what}[:, {i}].mean()")
    truth = exact_two_or_more(LIMITS)
    expect.estimate(s.call("escalation_share", b), truth, np.sqrt(truth * (1 - truth) / N),
                    what=f"escalation_share({what})")
