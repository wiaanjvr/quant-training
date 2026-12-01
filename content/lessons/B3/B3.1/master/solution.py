from itertools import product

import numpy as np

INCOME = [30_000, 52_000, 41_000, 47_000, 38_000]   # GBP, FLM CFA QWL GWC LWO
CUT_PROBS = [0.04, 0.09, 0.06, 0.11, 0.05]
CUT_FRACTION = 0.25
GRANTS = 193_000


def shortfall_probability(income, cut_probs, cut_fraction, grants):
    """Exact probability that total income is strictly below `grants`, with unconnected cuts.

    The sample space is every combination of cut and no cut. The outcomes are not equally likely, so each one
    is weighed by its own probability and the weights of the shortfall outcomes are added.
    """
    total = 0.0
    for outcome in product([False, True], repeat=len(income)):
        weight, received = 1.0, 0.0
        for cut, amount, p in zip(outcome, income, cut_probs):
            weight *= p if cut else 1 - p
            received += amount * (1 - cut_fraction) if cut else amount
        if received < grants:
            total += weight
    return total


def simulate_income(income, cut_probs, cut_fraction, n, rng):
    """n simulated total incomes, one per year, with unconnected cuts. Draws only from `rng`."""
    income = np.asarray(income, dtype=float)
    cuts = rng.random((n, len(income))) < np.asarray(cut_probs, dtype=float)
    return (income * np.where(cuts, 1 - cut_fraction, 1.0)).sum(axis=1)


def possible(guess, cut_probs):
    """True if `guess` for P(at least one cut) lies in the range the axioms allow, whatever the connection."""
    probs = np.asarray(cut_probs, dtype=float)
    lower, upper = probs.max(), min(1.0, probs.sum())
    return bool(0 <= guess <= 1 and lower <= guess <= upper)


exact = shortfall_probability(INCOME, CUT_PROBS, CUT_FRACTION, GRANTS)
rng = np.random.default_rng(20261201)
simulated = (simulate_income(INCOME, CUT_PROBS, CUT_FRACTION, 100_000, rng) < GRANTS).mean()
print(f"Shortfall probability, exact: {exact:.4f}; simulated from 100,000 years: {simulated:.4f}")
for guess in (0.05, 0.12, 0.30, 0.50):
    print(f"Guess {guess:.2f}: {'possible' if possible(guess, CUT_PROBS) else 'impossible on these estimates'}")
