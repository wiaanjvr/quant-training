import numpy as np


def cholesky(A):
    """The lower-triangular L with a positive diagonal and L @ L.T == A, by hand."""
    ...


def is_positive_semidefinite(A, tol=1e-10):
    """True when A is symmetric and its smallest eigenvalue is at least -tol."""
    ...


def simulate_returns(Sigma, T, rng):
    """T simulated days with covariance Sigma: Z @ L.T, with Z = rng.standard_normal((T, n))."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
A = np.array([[4.0, 2.0], [2.0, 5.0]])
print(cholesky(A))
print(np.linalg.cholesky(A))
