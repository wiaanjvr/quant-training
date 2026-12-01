import numpy as np
import pandas as pd


def gram_schmidt(A):
    """(Q, R) by modified Gram-Schmidt: orthonormal Q, upper-triangular R with a positive diagonal, Q @ R == A."""
    ...


def back_substitute(R, y):
    """Solve R x = y for an upper-triangular R, from the last unknown up."""
    ...


def least_squares(A, b):
    """The beta that minimises |b - A beta|, from R beta = Q' b."""
    ...


def project(A, b):
    """(fitted, residual): the projection of b onto the columns of A, and what is left."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav").pct_change(fill_method=None).iloc[1:]
X = np.column_stack([np.ones(len(navs)), navs["MWEI"], navs["SGBE"]])
y = navs["HAEF"].to_numpy()
print(least_squares(X, y))
print(np.linalg.lstsq(X, y, rcond=None)[0])
