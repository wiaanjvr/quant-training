import numpy as np


def vet_correlations(C, floor=1e-6):
    """(smallest eigenvalue, C itself or C repaired when that eigenvalue is below floor)."""
    ...


camille = np.array([[1.0, 0.9, 0.8], [0.9, 1.0, -0.2], [0.8, -0.2, 1.0]])   # EUR, GBP, ZAR
print(vet_correlations(camille))
