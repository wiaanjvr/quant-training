# Halberd's style analysis: style_betas, weakest_direction, truncated_betas and share_kept.
import numpy as np
import pandas as pd


def style_betas(F, y):
    """Ordinary least-squares slopes of y on an intercept and the columns of F."""
    X = np.column_stack([np.ones(len(F)), F])
    return np.linalg.lstsq(X, y, rcond=None)[0][1:]


def weakest_direction(F):
    """The smallest singular value of the centred F, and its right singular vector."""
    _, singular, Vt = np.linalg.svd(F - F.mean(axis=0), full_matrices=False)
    return float(singular[-1]), Vt[-1]


def truncated_betas(F, y, r):
    """Slopes from the pseudo-inverse of the centred F that keeps its r largest singular values."""
    U, singular, Vt = np.linalg.svd(F - F.mean(axis=0), full_matrices=False)
    yc = y - y.mean()
    return Vt[:r].T @ ((U[:, :r].T @ yc) / singular[:r])


def share_kept(F, r):
    """The share of the centred F's sum of squares kept by its best rank-r approximation."""
    singular = np.linalg.svd(F - F.mean(axis=0), compute_uv=False)
    return float((singular[:r] ** 2).sum() / (singular**2).sum())


navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
returns = navs.pct_change(fill_method=None).iloc[1:]
products = ["MWEI", "MWEF", "SGBE", "KGLD", "CPIT"]
F = returns[products].to_numpy()
y = returns["HAEF"].to_numpy()

for label, rows in [("whole history", slice(None)), ("first half", slice(0, 391)), ("second half", slice(391, None))]:
    print(f"{label:>13} ordinary: ", style_betas(F[rows], y[rows]).round(3))
    print(f"{label:>13} truncated:", truncated_betas(F[rows], y[rows], 4).round(3))
value, direction = weakest_direction(F)
print("weakest direction:", round(value, 5), dict(zip(products, direction.round(3))))
print("share kept by four directions:", round(share_kept(F, 4), 6))
