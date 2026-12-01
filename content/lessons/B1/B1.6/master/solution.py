# Assessment: the crisis pack.
import numpy as np


def crisis_covariance(vols, C, floor=1e-6):
    """The daily covariance matrix from volatilities and a hand-written correlation matrix, repaired if needed."""
    vols = np.asarray(vols, dtype=float)
    C = np.asarray(C, dtype=float)
    if C.ndim != 2 or C.shape[0] != C.shape[1] or vols.shape != (C.shape[0],):
        raise ValueError("C must be square, with one volatility per row")
    if not np.allclose(C, C.T) or not np.allclose(np.diag(C), 1.0) or np.abs(C).max() > 1.0:
        raise ValueError("C is not a correlation matrix in form")
    if np.any(vols <= 0):
        raise ValueError("every volatility must be positive")
    values, V = np.linalg.eigh(C)
    repaired = bool(values[0] < floor)
    if repaired:
        B = V @ np.diag(np.maximum(values, floor)) @ V.T
        scale = np.sqrt(np.diag(B))
        C = B / np.outer(scale, scale)
    return C * np.outer(vols, vols), repaired


def simulate_days(Sigma, n_days, rng):
    """n_days of simulated daily returns with covariance Sigma and mean zero: Z @ L.T."""
    L = np.linalg.cholesky(Sigma)
    Z = rng.standard_normal((n_days, L.shape[0]))
    return Z @ L.T


def worst_day(w, Sigma, n_days, rng, level=0.01):
    """The portfolio's daily return at the given quantile of n_days simulated days."""
    returns = simulate_days(Sigma, n_days, rng) @ np.asarray(w, dtype=float)
    return float(np.quantile(returns, level))


classes = ["global equities", "UK equities", "emerging equities", "government bonds", "corporate bonds", "gold", "listed property"]
crisis_C = np.array([
    [1.00, 0.92, 0.88, -0.50, 0.65, -0.20, 0.85],
    [0.92, 1.00, 0.80, -0.45, 0.60, -0.15, 0.80],
    [0.88, 0.80, 1.00, -0.35, 0.60, -0.10, 0.75],
    [-0.50, -0.45, -0.35, 1.00, 0.45, 0.35, -0.40],
    [0.65, 0.60, 0.60, 0.45, 1.00, 0.10, 0.55],
    [-0.20, -0.15, -0.10, 0.35, 0.10, 1.00, -0.15],
    [0.85, 0.80, 0.75, -0.40, 0.55, -0.15, 1.00],
])
crisis_vols = np.array([0.025, 0.024, 0.030, 0.006, 0.009, 0.015, 0.028])   # daily, as decimals
balanced = np.array([0.30, 0.10, 0.05, 0.25, 0.15, 0.05, 0.10])

Sigma, repaired = crisis_covariance(crisis_vols, crisis_C)
used = Sigma / np.outer(crisis_vols, crisis_vols)
print("repaired:", repaired, "| largest change to a correlation:", round(float(np.abs(used - crisis_C).max()), 3))
print("balanced portfolio, 1% worst day:", round(worst_day(balanced, Sigma, 20_000, np.random.default_rng(20261201)), 4))
