import numpy as np


def years_with_us(P):
    """Expected years until departure from each other state: row sums of the fundamental matrix."""
    Q = np.asarray(P, dtype=float)[:3, :3]
    return np.linalg.inv(np.eye(3) - Q).sum(axis=1)


print(years_with_us(np.array([[0.80, 0.12, 0.05, 0.03], [0.10, 0.75, 0.10, 0.05], [0.02, 0.08, 0.78, 0.12], [0, 0, 0, 1.0]])))
