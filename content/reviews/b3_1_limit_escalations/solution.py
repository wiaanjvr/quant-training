import numpy as np

LIMITS = [0.10, 0.06, 0.15]   # concentration, currency, liquidity


def simulate_breaches(probs, n, rng):
    """(n, len(probs)) boolean array: one simulated day per row, True where that limit is breached."""
    probs = np.asarray(probs, dtype=float)
    return rng.random((n, len(probs))) < probs


def escalation_share(breaches):
    """Share of rows with two or more breaches."""
    return float((np.asarray(breaches).sum(axis=1) >= 2).mean())


rng = np.random.default_rng(20261201)
print(f"Escalated on {escalation_share(simulate_breaches(LIMITS, 200_000, rng)):.4f} of simulated days")
