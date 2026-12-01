import numpy as np


def effective_holdings(weights):
    """One over the sum of squared weights."""
    w = np.asarray(weights, dtype=float)
    return 1 / (w**2).sum()


def active_share(weights, benchmark):
    """Half the 1-norm of the difference between two weight vectors."""
    w, b = np.asarray(weights, dtype=float), np.asarray(benchmark, dtype=float)
    if w.shape != b.shape:
        raise ValueError(f"weight vectors of lengths {len(w)} and {len(b)} cannot be compared")
    return 0.5 * np.abs(w - b).sum()


fund = [0.22, 0.18, 0.15, 0.12, 0.10, 0.08, 0.06, 0.05, 0.04]
index = [0.10, 0.12, 0.08, 0.11, 0.09, 0.15, 0.13, 0.12, 0.10]
print(round(effective_holdings(fund), 2), round(active_share(fund, index), 2))
