import numpy as np

LIMITS = [0.10, 0.06, 0.15]   # concentration, currency, liquidity


def simulate_breaches(probs, n, rng):
    """(n, len(probs)) boolean array: one simulated day per row, True where that limit is breached."""
    ...


def escalation_share(breaches):
    """Share of rows with two or more breaches."""
    ...
