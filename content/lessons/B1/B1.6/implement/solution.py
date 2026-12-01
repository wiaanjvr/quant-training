import numpy as np


def cholesky(A):
    """The lower-triangular L with a positive diagonal and L @ L.T == A, by hand."""
    A = np.asarray(A, dtype=float)
    if A.ndim != 2 or A.shape[0] != A.shape[1] or not np.allclose(A, A.T):
        raise ValueError("Cholesky needs a square, symmetric matrix")
    n = A.shape[0]
    L = np.zeros((n, n))
    for j in range(n):
        pivot = A[j, j] - L[j, :j] @ L[j, :j]
        if pivot <= 0:
            raise ValueError(f"not positive definite: column {j} would need the square root of {pivot:.3g}")
        L[j, j] = np.sqrt(pivot)
        for i in range(j + 1, n):
            L[i, j] = (A[i, j] - L[i, :j] @ L[j, :j]) / L[j, j]
    return L


def is_positive_semidefinite(A, tol=1e-10):
    """True when A is symmetric and its smallest eigenvalue is at least -tol."""
    A = np.asarray(A, dtype=float)
    if A.ndim != 2 or A.shape[0] != A.shape[1] or not np.allclose(A, A.T):
        return False
    return bool(np.linalg.eigvalsh(A)[0] >= -tol)


def simulate_returns(Sigma, T, rng):
    """T simulated days with covariance Sigma: Z @ L.T, with Z = rng.standard_normal((T, n))."""
    L = cholesky(Sigma)
    Z = rng.standard_normal((T, L.shape[0]))
    return Z @ L.T


# Try your functions here. Run executes this file; Submit assesses the functions.
A = np.array([[4.0, 2.0], [2.0, 5.0]])
print(cholesky(A))
print(is_positive_semidefinite(np.array([[1.0, 0.9, 0.9], [0.9, 1.0, -0.5], [0.9, -0.5, 1.0]])))
sim = simulate_returns(A, 50_000, np.random.default_rng(20261201))
print(np.cov(sim, rowvar=False).round(2))
