import numpy as np


def eigen_2x2(A):
    """Eigenvalues (largest first) and unit eigenvectors (as columns) of a symmetric 2 by 2 matrix."""
    a, b, d = float(A[0, 0]), float(A[0, 1]), float(A[1, 1])
    trace = a + d
    det = a * d - b * b
    disc = max(trace * trace - 4 * det, 0.0) ** 0.5
    values = np.array([(trace + disc) / 2, (trace - disc) / 2])
    if abs(b) < 1e-15:
        # diagonal: the axes are the eigenvectors, the larger diagonal entry's axis first
        vectors = np.eye(2) if a >= d else np.array([[0.0, 1.0], [1.0, 0.0]])
        return values, vectors
    vectors = np.zeros((2, 2))
    for k, lam in enumerate(values):
        column = np.array([b, lam - a])
        vectors[:, k] = column / np.linalg.norm(column)
    return values, vectors


def power_iteration(A, iterations, rng):
    """The top eigenvalue and unit eigenvector of a covariance matrix, by repeated multiplication."""
    v = rng.normal(size=A.shape[0])
    v = v / np.linalg.norm(v)
    for _ in range(iterations):
        v = A @ v
        v = v / np.linalg.norm(v)
    return rayleigh(A, v), v


def rayleigh(A, v):
    """v' A v / v' v."""
    return float(v @ A @ v / (v @ v))


# Try your functions here. Run executes this file; Submit assesses the functions.
two_funds = np.array([[0.04, 0.012], [0.012, 0.09]])
print(eigen_2x2(two_funds))
print(power_iteration(two_funds, 50, np.random.default_rng(20261201)))
