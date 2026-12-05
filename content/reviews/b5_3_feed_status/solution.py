import numpy as np


def feed_outlook(P):
    """Long-run share of mornings in each state, and the expected length of an outage."""
    P = np.asarray(P, dtype=float)
    A = np.vstack([P.T - np.eye(3), np.ones(3)])
    long_run = np.linalg.lstsq(A, np.r_[0.0, 0.0, 0.0, 1.0], rcond=None)[0]
    return {"long_run": long_run, "outage_days": float(1 / (1 - P[2, 2]))}


print(feed_outlook(np.array([[0.94, 0.05, 0.01], [0.50, 0.40, 0.10], [0.30, 0.20, 0.50]])))
