import numpy as np


def most_likely_loss(sensitivities, vols, correlation, loss):
    """The most likely factor moves that lose `loss` under a linear P&L, and their distance in standard deviations."""
    s = np.asarray(sensitivities, dtype=float)
    v1, v2 = vols
    S = np.array([[v1 ** 2, correlation * v1 * v2], [correlation * v1 * v2, v2 ** 2]])
    q = s @ S @ s
    return -loss * (S @ s) / q, float(loss / np.sqrt(q))
