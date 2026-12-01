import numpy as np

TOBIAS = [0.04, 0.09, 0.06, 0.11, 0.05]   # FLM, CFA, QWL, GWC, LWO: research's estimates of a cut this year


def prob_at_least_one(probs):
    """Probability that at least one event happens, treating the events as unconnected.

    The complement of "at least one" is "none", and for unconnected events P(none) is the product of the
    chances that each one does not happen.
    """
    probs = np.asarray(probs, dtype=float)
    return float(1 - np.prod(1 - probs))


def union_bounds(probs):
    """(lower, upper): the range P(at least one) can take, whatever the connection between the events.

    The union contains every event, so it is at least the largest probability; overlaps can only shrink a
    union, so it is at most the sum, and no probability exceeds 1.
    """
    probs = np.asarray(probs, dtype=float)
    return float(probs.max()), float(min(1.0, probs.sum()))


def simulate_cuts(probs, n, rng):
    """(n, len(probs)) boolean array: one simulated year per row, True where that holding cuts.

    A uniform draw on [0, 1) is below p with probability p. Draws only from `rng`.
    """
    probs = np.asarray(probs, dtype=float)
    return rng.random((n, len(probs))) < probs


def share_with_any(cuts):
    """Share of rows containing at least one True."""
    return float(np.asarray(cuts).any(axis=1).mean())


rng = np.random.default_rng(20261201)
estimate = share_with_any(simulate_cuts(TOBIAS, 100_000, rng))
lower, upper = union_bounds(TOBIAS)
print(f"Exact, if the cuts are unconnected: {prob_at_least_one(TOBIAS):.4f}")
print(f"Simulated from 100,000 years:       {estimate:.4f}")
print(f"Possible whatever the connection:   {lower:.2f} to {upper:.2f}")
