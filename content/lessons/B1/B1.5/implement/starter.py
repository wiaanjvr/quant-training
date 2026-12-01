import numpy as np


def eigen_2x2(A):
    """Eigenvalues (largest first) and unit eigenvectors (as columns) of a symmetric 2 by 2 matrix."""
    ...


def power_iteration(A, iterations, rng):
    """The top eigenvalue and unit eigenvector of a covariance matrix, by repeated multiplication."""
    ...


def rayleigh(A, v):
    """v' A v / v' v."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
two_funds = np.array([[0.04, 0.012], [0.012, 0.09]])
print(eigen_2x2(two_funds))
print(np.linalg.eigh(two_funds))
