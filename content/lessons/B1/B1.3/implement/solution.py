import numpy as np


def det3(A):
    """The determinant of a 3 by 3 matrix, by cofactor expansion along the first row."""
    (a11, a12, a13), (a21, a22, a23), (a31, a32, a33) = A
    return (a11 * (a22 * a33 - a23 * a32)
            - a12 * (a21 * a33 - a23 * a31)
            + a13 * (a21 * a32 - a22 * a31))


def solve_by_elimination(A, b):
    """Solve A w = b by Gaussian elimination with partial pivoting; ValueError if singular."""
    A = np.array(A, dtype=float)
    b = np.array(b, dtype=float)
    n = A.shape[0]
    for k in range(n):
        p = k + int(np.argmax(np.abs(A[k:, k])))       # the largest pivot available in column k
        if p != k:
            A[[k, p]] = A[[p, k]]
            b[[k, p]] = b[[p, k]]
        if abs(A[k, k]) < 1e-12:
            raise ValueError(f"the system is singular: no usable pivot in column {k}")
        for i in range(k + 1, n):
            factor = A[i, k] / A[k, k]
            A[i, k:] = A[i, k:] - factor * A[k, k:]
            b[i] = b[i] - factor * b[k]
    w = np.zeros(n)
    for i in range(n - 1, -1, -1):
        w[i] = (b[i] - (A[i, i + 1:] * w[i + 1:]).sum()) / A[i, i]
    return w


def inverse2(A):
    """The inverse of a 2 by 2 matrix from the formula; ValueError if singular."""
    (a, b), (c, d) = A
    det = a * d - b * c
    if abs(det) < 1e-12:
        raise ValueError("singular: the determinant is zero")
    return np.array([[d, -b], [-c, a]]) / det


# Try your functions here. Run executes this file; Submit assesses the functions.
A = np.array([[0.25, 0.55, 0.97], [0.55, 0.40, 0.00], [0.20, 0.05, 0.03]])   # Kingsmere, Otterburn, Fallowfield
target = np.array([0.60, 0.30, 0.10])
print(det3(A), np.linalg.det(A))
print(solve_by_elimination(A, target), np.linalg.solve(A, target))
