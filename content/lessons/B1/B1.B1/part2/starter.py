# What really drives the model portfolios, part 2: the models' risk.
# Write model_weights, model_volatility, sector_shares, risk_heatmap and simulate_models to Naledi's specification.
# The reference solution to part 1 is below; use it as it is or replace it with your own.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


def covariance_estimate(history, floor=1e-6):
    """Pairwise correlations, repaired if any eigenvalue is below floor, scaled by each name's own volatility."""
    C = history.corr().to_numpy()
    vol = history.std().to_numpy()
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


history = pd.read_csv("sleeve_history.csv", index_col="date")
regimes = pd.read_csv("regimes.csv")
sleeve = pd.read_csv("equity_sleeve.csv")
models = pd.read_csv("model_portfolios.csv")
profiles = ["conservative", "balanced", "growth"]
Sigma_normal, _ = covariance_estimate(history)
Sigma_stress, _ = covariance_estimate(stress_history(history, regimes))
