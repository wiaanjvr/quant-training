import numpy as np

TOBIAS = [0.04, 0.09, 0.06, 0.11, 0.05]   # FLM, CFA, QWL, GWC, LWO: research's estimates of a cut this year


def prob_at_least_one(probs):
    """Probability that at least one event happens, treating the events as unconnected."""
    ...


def union_bounds(probs):
    """(lower, upper): the range P(at least one) can take, whatever the connection between the events."""
    ...


def simulate_cuts(probs, n, rng):
    """(n, len(probs)) boolean array: one simulated year per row, True where that holding cuts."""
    ...


def share_with_any(cuts):
    """Share of rows containing at least one True."""
    ...


print("Exact, unconnected:", prob_at_least_one(TOBIAS))
print("Bounds:", union_bounds(TOBIAS))
