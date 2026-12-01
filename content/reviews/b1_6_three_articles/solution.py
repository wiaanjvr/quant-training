import numpy as np


def vet_correlations(C, floor=1e-6):
    """(smallest eigenvalue, C itself or C repaired when that eigenvalue is below floor)."""
    values, V = np.linalg.eigh(C)
    if values[0] >= floor:
        return float(values[0]), C
    B = V @ np.diag(np.maximum(values, floor)) @ V.T
    scale = np.sqrt(np.diag(B))
    return float(values[0]), B / np.outer(scale, scale)


camille = np.array([[1.0, 0.9, 0.8], [0.9, 1.0, -0.2], [0.8, -0.2, 1.0]])   # EUR, GBP, ZAR
smallest, used = vet_correlations(camille)
print("smallest eigenvalue:", round(smallest, 4))
print(used.round(3))
