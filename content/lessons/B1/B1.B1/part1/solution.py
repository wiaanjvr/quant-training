# What really drives the model portfolios, part 1: the estimates.
import numpy as np
import pandas as pd


def covariance_estimate(history, floor=1e-6):
    """Pairwise correlations, repaired if any eigenvalue is below floor, scaled by each name's own volatility."""
    C = history.corr().to_numpy()
    vol = history.std().to_numpy()                  # ddof=1, each name over its own available days
    values, V = np.linalg.eigh(C)
    repaired = bool(values[0] < floor)
    if repaired:
        B = V @ np.diag(np.maximum(values, floor)) @ V.T
        scale = np.sqrt(np.diag(B))
        C = B / np.outer(scale, scale)
    return C * np.outer(vol, vol), repaired


def stress_history(history, regimes):
    """The rows of history on high-volatility days, in date order."""
    dates = regimes.loc[regimes["regime"] == "high_volatility", "date"]
    return history[history.index.isin(dates)].sort_index()


def test_stress_estimate_can_be_factorised():
    history = pd.read_csv("sleeve_history.csv", index_col="date")
    Sigma, repaired = covariance_estimate(stress_history(history, pd.read_csv("regimes.csv")))
    np.linalg.cholesky(Sigma)
    assert repaired


def test_diagonal_holds_each_names_own_variance():
    history = pd.DataFrame({"A": [0.01, -0.02, 0.03, None, 0.00], "B": [0.02, 0.01, None, -0.01, 0.01],
                            "C": [-0.01, 0.00, 0.02, 0.01, None]})
    Sigma, _ = covariance_estimate(history)
    np.testing.assert_allclose(np.diag(Sigma), history.var().to_numpy())


history = pd.read_csv("sleeve_history.csv", index_col="date")
regimes = pd.read_csv("regimes.csv")
for label, rows in [("normal", history), ("stress", stress_history(history, regimes))]:
    Sigma, repaired = covariance_estimate(rows)
    vol = np.sqrt(np.diag(Sigma))
    print(f"{label}: {len(rows)} days, repaired {repaired}, smallest pairwise eigenvalue "
          f"{np.linalg.eigvalsh(rows.corr().to_numpy())[0]:.4f}, condition number used "
          f"{np.linalg.cond(Sigma / np.outer(vol, vol)):.3g}")
