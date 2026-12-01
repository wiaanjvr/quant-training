import numpy as np

from qcheck import check, expect, short

INCOME = [30_000, 52_000, 41_000, 47_000, 38_000]
PROBS = [0.04, 0.09, 0.06, 0.11, 0.05]
FRACTION = 0.25
N = 200_000


def outcomes(income, probs, fraction):
    """Every outcome as a row of a bit matrix, with its probability and its total income. An independent
    route to the same sample space as itertools.product."""
    k = len(income)
    bits = ((np.arange(2**k)[:, None] >> np.arange(k)) & 1).astype(bool)
    p, inc = np.asarray(probs, dtype=float), np.asarray(income, dtype=float)
    weights = np.where(bits, p, 1 - p).prod(axis=1)
    totals = np.where(bits, inc * (1 - fraction), inc).sum(axis=1)
    return weights, totals


def reference(income, probs, fraction, grants):
    weights, totals = outcomes(income, probs, fraction)
    return round(float(weights[totals < grants].sum()), 12)


def shortfall(s, income, probs, fraction, grants, label):
    expect.close(s.call("shortfall_probability", income, probs, fraction, grants),
                 reference(income, probs, fraction, grants), kind="closed_form",
                 what=f"shortfall_probability({label}, {grants:_})")


def simulated(s, n, seed):
    what = f"simulate_income(INCOME, PROBS, 0.25, {n}, rng)"
    totals = s.call("simulate_income", INCOME, PROBS, FRACTION, n, rng=np.random.default_rng(seed))
    expect.true(isinstance(totals, np.ndarray), f"`{what}` should return a NumPy array, but it returned {short(totals)}.")
    expect.true(totals.shape == (n,), f"`{what}` should hold {n} totals, one per simulated year, but its shape is {totals.shape}.")
    return totals, what


@check("The foundation's shortfall probability, and a case where one cut is enough", concept="prob.sample_space",
       feedback="Weigh each combination of cuts by its own probability: the product of p for each holding that cuts "
       "and 1 - p for each that does not. Then add the weights of the combinations whose income is below the grants. "
       "A cut takes `cut_fraction` of that holding's income away.")
def main(s):
    shortfall(s, INCOME, PROBS, FRACTION, 193_000, "INCOME, PROBS, 0.25")
    shortfall(s, INCOME, PROBS, FRACTION, 196_000, "INCOME, PROBS, 0.25")


@check("Grants above any possible income, and below the worst case", category="edge", concept="prob.complement_union",
       feedback="If the grants exceed the full income, every year is a shortfall: the event is the whole sample "
       "space, with probability 1. If they are below the income with every holding cut, the event is empty.")
def extremes(s):
    shortfall(s, INCOME, PROBS, FRACTION, 250_000, "INCOME, PROBS, 0.25")
    shortfall(s, INCOME, PROBS, FRACTION, 150_000, "INCOME, PROBS, 0.25")


@check("simulate_income: one possible total per simulated year", concept="prob.simulation",
       feedback="Return a one-dimensional array of n totals. Every total must be one the foundation could actually "
       "receive: each holding pays its full income, or its income less the cut.")
def sim_shape(s):
    totals, what = simulated(s, 2000, 20261202)
    _, possible_totals = outcomes(INCOME, PROBS, FRACTION)
    on_grid = np.isclose(totals[:, None], possible_totals[None, :], atol=1e-6).any(axis=1)
    if not on_grid.all():
        expect.true(False, f"`{what}` contains totals no combination of cuts can produce, such as "
                    f"{float(totals[~on_grid][0]):,.2f}.")


@check("The same seed reproduces the simulation, and nothing comes from global random state",
       concept="se.reproducibility",
       feedback="Draw every number from the `rng` you are given. `np.random....` and `random....` use hidden global "
       "state, so a seed passed in would not reproduce the result.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulate_income"),
                "`simulate_income` draws from global random state (`np.random....` or `random....`) instead of `rng`.")
    s.expect_reproducible("simulate_income", INCOME, PROBS, FRACTION, 500)


@check("Years with no cut occur at the rate the estimates imply", category="numerical", concept="prob.simulation",
       feedback="A year with no cut pays the full GBP 208,000, and with unconnected cuts it happens with probability "
       "equal to the product of (1 - p). Each holding must cut with its own probability, independently.")
def no_cut(s):
    totals, what = simulated(s, N, 20261203)
    truth = float(np.prod(1 - np.array(PROBS)))
    expect.estimate(np.isclose(totals, sum(INCOME)).mean(), truth, np.sqrt(truth * (1 - truth) / N),
                    what=f"share of {what} equal to the full income")


@check("The simulated shortfall agrees with the exact probability", category="numerical", concept="prob.simulation",
       feedback="The share of simulated years with income strictly below GBP 193,000 estimates the same probability "
       "your exact function computes. If the two disagree by many standard errors, one of them treats a cut differently.")
def sim_shortfall(s):
    totals, what = simulated(s, N, 20261204)
    truth = reference(INCOME, PROBS, FRACTION, 193_000)
    expect.estimate((totals < 193_000).mean(), truth, np.sqrt(truth * (1 - truth) / N),
                    what=f"({what} < 193_000).mean()")


@check("The advisers' four guesses", concept="prob.complement_union",
       feedback="Whatever the connection, P(at least one cut) lies between the largest single probability and the "
       "sum of them all (capped at 1). A guess is possible exactly when it lies in that range.")
def guesses(s):
    for guess, expected in [(0.05, False), (0.12, True), (0.30, True), (0.50, False)]:
        got = s.call("possible", guess, PROBS)
        expect.true(isinstance(got, (bool, np.bool_)), f"`possible({guess}, PROBS)` should return True or False, but it returned {short(got)}.")
        expect.true(bool(got) == expected, f"`possible({guess}, PROBS)` should be {expected}, but it is {bool(got)}.")


@check("Hidden check", hidden=True, category="edge", concept="prob.sample_space",
       feedback="A hidden case sets the grants exactly equal to a total the foundation can receive. A shortfall is "
       "income strictly below the grants: an income equal to them covers them, so that outcome is not in the event.")
def strict(s):
    shortfall(s, INCOME, PROBS, FRACTION, 195_000, "INCOME, PROBS, 0.25")
    shortfall(s, INCOME, PROBS, FRACTION, 208_000, "INCOME, PROBS, 0.25")


@check("Hidden check", hidden=True, category="edge", concept="prob.sample_space",
       feedback="A hidden case has a holding that cannot cut (probability 0), a cut that removes a whole dividend, "
       "and a longer list of holdings. Build the sample space from however many holdings you are given, and weigh "
       "every outcome by its own probability.")
def general(s):
    shortfall(s, [10_000, 20_000, 5_000], [0.0, 0.3, 0.5], 1.0, 22_000, "three holdings, one that cannot cut")
    income = [12_000, 8_000, 15_000, 9_500, 11_000, 7_250, 14_000, 10_000]
    probs = [0.03, 0.12, 0.07, 0.2, 0.05, 0.1, 0.08, 0.15]
    shortfall(s, income, probs, 0.5, 79_000, "eight holdings")


@check("Hidden check", hidden=True, category="edge", concept="prob.complement_union",
       feedback="A hidden case tests guesses exactly at the bounds (both are reachable, so both are possible), "
       "estimates that add up to more than one (the upper bound is then 1), and numbers outside 0 to 1, which are "
       "never probabilities.")
def possible_edges(s):
    for guess, probs, expected in [(0.11, PROBS, True), (0.75, [0.25, 0.5], True), (1.0, [0.6, 0.7], True),
                                   (0.65, [0.6, 0.7], False), (-0.1, PROBS, False), (1.2, [0.6, 0.7], False)]:
        got = s.call("possible", guess, probs)
        expect.true(bool(got) == expected, f"A guess of {guess} with estimates {probs} should be "
                    f"{'possible' if expected else 'impossible'}.")
