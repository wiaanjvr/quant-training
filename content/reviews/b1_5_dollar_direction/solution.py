import numpy as np
import pandas as pd


def top_eigenpair(Sigma, iterations, rng):
    """The top eigenvalue and unit eigenvector of a covariance matrix, by power iteration."""
    v = rng.normal(size=Sigma.shape[0])
    v = v / np.linalg.norm(v)
    for _ in range(iterations):
        v = Sigma @ v
        v = v / np.linalg.norm(v)
    if v.sum() < 0:
        v = -v
    return float(v @ Sigma @ v), v


rates = pd.read_csv("fx_rates.csv").pivot(index="date", columns="currency", values="usd_per_unit")
Sigma = rates.pct_change(fill_method=None).iloc[1:].cov().to_numpy()
value, v = top_eigenpair(Sigma, 30, np.random.default_rng(20261201))
print(dict(zip(rates.columns, v.round(3))), "share:", round(value / np.trace(Sigma), 3))
