import numpy as np


def correlated_pairs(vol_1, vol_2, rho, n, rng):
    """Two correlated normal daily returns, through the Cholesky factor of their covariance."""
    cov = np.array([[vol_1**2, rho * vol_1 * vol_2], [rho * vol_1 * vol_2, vol_2**2]])
    return rng.standard_normal((n, 2)) @ np.linalg.cholesky(cov).T


days = correlated_pairs(0.005, 0.0046, 0.6, 100_000, np.random.default_rng(20261232))
print(days.std(axis=0, ddof=1), np.corrcoef(days.T)[0, 1])
