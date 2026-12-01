import numpy as np


def matmul(A, B):
    """The product of an (m, p) and a (p, n) matrix, shape (m, n), built by hand."""
    rows, inner = A.shape
    inner_b, columns = B.shape
    if inner != inner_b:
        raise ValueError(f"cannot multiply shapes {A.shape} and {B.shape}: inner sizes {inner} and {inner_b} differ")
    result = np.zeros((rows, columns))
    for i in range(rows):
        for k in range(columns):
            total = 0.0
            for j in range(inner):
                total += A[i, j] * B[j, k]
            result[i, k] = total
    return result


def transpose(A):
    """The transpose of a 2-D array, built by hand."""
    rows, columns = A.shape
    result = np.zeros((columns, rows))
    for i in range(rows):
        for j in range(columns):
            result[j, i] = A[i, j]
    return result


def is_symmetric(A):
    """True if A is square and equal to its transpose within 1e-12."""
    rows, columns = A.shape
    if rows != columns:
        return False
    return bool((abs(A - transpose(A)) <= 1e-12).all())


def gram(W):
    """W times its own transpose: the dot product of every pair of rows."""
    return matmul(W, transpose(W))


# Try your functions here. Run executes this file; Submit assesses the functions.
shear = np.array([[1.0, 1.0], [0.0, 1.0]])
scale = np.array([[2.0, 0.0], [0.0, 0.5]])
print(matmul(shear, scale))
print(matmul(scale, shear))
