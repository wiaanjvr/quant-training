import numpy as np
import pandas as pd


def gram_schmidt(A):
    """(Q, R) by modified Gram-Schmidt: orthonormal Q, upper-triangular R with a positive diagonal, Q @ R == A."""
    A = np.asarray(A, dtype=float)
    T, k = A.shape
    Q = np.zeros((T, k))
    R = np.zeros((k, k))
    for j in range(k):
        remainder = A[:, j].copy()
        for i in range(j):
            R[i, j] = Q[:, i] @ remainder
            remainder = remainder - R[i, j] * Q[:, i]
        R[j, j] = np.linalg.norm(remainder)
        if R[j, j] < 1e-10 * np.linalg.norm(A[:, j]):
            raise ValueError(f"column {j} is a combination of the columns before it")
        Q[:, j] = remainder / R[j, j]
    return Q, R


def back_substitute(R, y):
    """Solve R x = y for an upper-triangular R, from the last unknown up."""
    k = R.shape[0]
    x = np.zeros(k)
    for i in range(k - 1, -1, -1):
        x[i] = (y[i] - R[i, i + 1:] @ x[i + 1:]) / R[i, i]
    return x


def least_squares(A, b):
    """The beta that minimises |b - A beta|, from R beta = Q' b."""
    Q, R = gram_schmidt(A)
    return back_substitute(R, Q.T @ b)


def project(A, b):
    """(fitted, residual): the projection of b onto the columns of A, and what is left."""
    Q, _ = gram_schmidt(A)
    fitted = Q @ (Q.T @ b)
    return fitted, b - fitted


# Try your functions here. Run executes this file; Submit assesses the functions.
navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav").pct_change(fill_method=None).iloc[1:]
X = np.column_stack([np.ones(len(navs)), navs["MWEI"], navs["SGBE"]])
y = navs["HAEF"].to_numpy()
print("by QR:  ", least_squares(X, y))
print("lstsq:  ", np.linalg.lstsq(X, y, rcond=None)[0])
fitted, residual = project(X, y)
print("X' r:   ", X.T @ residual)
