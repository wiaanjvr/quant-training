import numpy as np
import pandas as pd


def svd_from_eigh(X):
    """(U, s, Vt) of X from the eigen-decomposition of X' X, singular values in descending order."""
    ...


def low_rank(X, r):
    """The best rank-r approximation of X."""
    ...


def pseudo_inverse(X, rcond=1e-12):
    """V diag(1/s, or 0 below rcond times the largest) U'."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
F = navs[["MWEI", "MWEF", "SGBE", "KGLD", "CPIT"]].pct_change(fill_method=None).iloc[1:].to_numpy()
Fc = F - F.mean(axis=0)
print(np.linalg.svd(Fc, compute_uv=False))
