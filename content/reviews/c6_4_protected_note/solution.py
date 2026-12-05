import numpy as np


def protected_note_var(index_returns, notional, price, confidence):
    """VaR in money of a 95%-protected note with 150% participation, capped at a payoff of 1.20."""
    payoff = np.minimum(0.95 + 1.5 * np.maximum(np.asarray(index_returns, dtype=float), 0.0), 1.20)
    return float(-np.quantile(notional * (payoff - price), 1 - confidence))
