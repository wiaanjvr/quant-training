# Assessment: every mix that hits the target.
import numpy as np
import pandas as pd


def numerical_rank(A, rtol=1e-10):
    """The number of singular values above rtol times the largest."""
    singular = np.linalg.svd(np.asarray(A, dtype=float), compute_uv=False)
    return int((singular > rtol * singular[0]).sum())


def smallest_mix(A, b, rtol=1e-10):
    """The minimum-length weights among those closest to b: the truncated pseudo-inverse solution."""
    U, singular, Vt = np.linalg.svd(np.asarray(A, dtype=float), full_matrices=False)
    keep = singular > rtol * singular[0]
    inverse = np.zeros_like(singular)
    inverse[keep] = 1.0 / singular[keep]
    return Vt.T @ (inverse * (U.T @ np.asarray(b, dtype=float)))


def neutral_switches(A, rtol=1e-10):
    """Orthonormal columns spanning every change in weights that leaves A @ w unchanged."""
    A = np.asarray(A, dtype=float)
    _, _, Vt = np.linalg.svd(A, full_matrices=True)
    return Vt[numerical_rank(A, rtol):].T


factsheets = pd.read_csv("factsheets.csv").set_index("fund_id")
funds = list(factsheets.index)
A = factsheets.loc[funds, ["equity", "bonds", "cash"]].to_numpy().T
target = np.array([0.60, 0.30, 0.10])
print("rank of the approved list:", numerical_rank(A))
print("smallest mix:", dict(zip(funds, smallest_mix(A, target).round(4))))
print("neutral switches:", neutral_switches(A).shape[1])
