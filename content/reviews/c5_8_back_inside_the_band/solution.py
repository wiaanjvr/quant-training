import numpy as np


def band_trade(weights, targets, band, to):
    """(new weights, turnover) under a tolerance band traded to the target or to the band's edge."""
    deviation = np.abs(weights - targets).max()
    if deviation <= band:
        return weights.copy(), 0.0
    new = targets.copy() if to == "target" else targets + (weights - targets) * band / deviation
    return new, float(np.abs(new - weights).sum())


w = np.array([0.565, 0.350, 0.085])
t = np.array([0.50, 0.40, 0.10])
for rule in ("target", "edge"):
    print(rule, round(band_trade(w, t, 0.04, rule)[1], 4))
