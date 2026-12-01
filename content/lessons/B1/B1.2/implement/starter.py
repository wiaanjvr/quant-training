import numpy as np


def matmul(A, B):
    """The product of an (m, p) and a (p, n) matrix, shape (m, n), built by hand."""
    ...


def transpose(A):
    """The transpose of a 2-D array, built by hand."""
    ...


def is_symmetric(A):
    """True if A is square and equal to its transpose within 1e-12."""
    ...


def gram(W):
    """W times its own transpose: the dot product of every pair of rows."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
shear = np.array([[1.0, 1.0], [0.0, 1.0]])
scale = np.array([[2.0, 0.0], [0.0, 0.5]])
print(matmul(shear, scale))
print(matmul(scale, shear))
