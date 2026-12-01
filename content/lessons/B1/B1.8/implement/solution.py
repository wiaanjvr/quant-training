import numpy as np
import pandas as pd


def svd_from_eigh(X):
    """(U, s, Vt) of X from the eigen-decomposition of X' X, singular values in descending order."""
    X = np.asarray(X, dtype=float)
    values, V = np.linalg.eigh(X.T @ X)
    values, V = values[::-1], V[:, ::-1]
    singular = np.sqrt(np.clip(values, 0.0, None))
    if singular[-1] < 1e-8 * singular[0]:
        raise ValueError("the columns of X are dependent: U is not defined for a zero singular value")
    U = X @ V / singular
    return U, singular, V.T


def low_rank(X, r):
    """The best rank-r approximation of X."""
    U, singular, Vt = np.linalg.svd(X, full_matrices=False)
    return U[:, :r] * singular[:r] @ Vt[:r]


def pseudo_inverse(X, rcond=1e-12):
    """V diag(1/s, or 0 below rcond times the largest) U'."""
    U, singular, Vt = np.linalg.svd(X, full_matrices=False)
    keep = singular > rcond * singular[0]
    inverse = np.zeros_like(singular)
    inverse[keep] = 1.0 / singular[keep]
    return Vt.T * inverse @ U.T


# Try your functions here. Run executes this file; Submit assesses the functions.
navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
F = navs[["MWEI", "MWEF", "SGBE", "KGLD", "CPIT"]].pct_change(fill_method=None).iloc[1:].to_numpy()
Fc = F - F.mean(axis=0)
U, singular, Vt = svd_from_eigh(Fc)
print("singular values:", singular)
print("weakest direction:", Vt[-1].round(3))
print("share kept by rank 4:", round(float((singular[:4] ** 2).sum() / (singular**2).sum()), 6))
