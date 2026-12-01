# What really drives the model portfolios, part 2: the models' risk.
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


def model_weights(models, sleeve, profiles):
    """W: each profile's sector targets split equally among the sleeve's names in each sector."""
    sectors = sorted(sleeve["sector"].unique())
    targets = models.pivot(index="risk_profile", columns="sector", values="target_weight").reindex(index=profiles).fillna(0.0)
    missing = [sector for sector in targets.columns if sector not in sectors and (targets[sector] != 0).any()]
    if missing:
        raise ValueError(f"no name in the sleeve for the sector(s) {missing}")
    T = targets.reindex(columns=sectors, fill_value=0.0).to_numpy()
    S = (sleeve["sector"].to_numpy()[:, None] == np.array(sectors)[None, :]).astype(float)   # names x sectors
    return T @ (S / S.sum(axis=0)).T


def model_volatility(W, Sigma):
    """Every model's annualised volatility: the square root of 252 times w' Sigma w, row by row."""
    return np.sqrt(((W @ Sigma) * W).sum(axis=1) * 252)


def sector_shares(W, Sigma, sleeve, profiles):
    """Each sector's share of each model's variance: w_i (Sigma w)_i added up over the sector's names."""
    sectors = sorted(sleeve["sector"].unique())
    S = (sleeve["sector"].to_numpy()[:, None] == np.array(sectors)[None, :]).astype(float)
    contributions = W * (W @ Sigma)
    shares = contributions @ S / contributions.sum(axis=1, keepdims=True)
    return pd.DataFrame(shares, index=profiles, columns=sectors)


def risk_heatmap(shares):
    """The sector shares as an annotated heatmap on a scale from zero."""
    fig, ax = plt.subplots(figsize=(11, 3.6))
    sns.heatmap(shares, vmin=0, vmax=max(0.4, float(shares.to_numpy().max())), cmap="YlOrBr", annot=True, fmt=".2f", ax=ax)
    ax.set_title("Share of each model's variance by sector, normal estimate")
    ax.set_xlabel("")
    ax.set_ylabel("")
    return fig


def simulate_models(W, Sigma, n_days, rng):
    """n_days of simulated daily returns for every model: Cholesky-correlated name returns, times the weights."""
    L = np.linalg.cholesky(Sigma)
    names = rng.standard_normal((n_days, Sigma.shape[0])) @ L.T
    return names @ W.T


history = pd.read_csv("sleeve_history.csv", index_col="date")
regimes = pd.read_csv("regimes.csv")
sleeve = pd.read_csv("equity_sleeve.csv")
models = pd.read_csv("model_portfolios.csv")
profiles = ["conservative", "balanced", "growth"]
Sigma_normal, _ = covariance_estimate(history)
Sigma_stress, _ = covariance_estimate(stress_history(history, regimes))

W = model_weights(models, sleeve, profiles)
for label, Sigma in [("normal", Sigma_normal), ("stress", Sigma_stress)]:
    print(f"{label} volatility:", dict(zip(profiles, model_volatility(W, Sigma).round(4))))
risk_heatmap(sector_shares(W, Sigma_normal, sleeve, profiles))
days = simulate_models(W, Sigma_stress, 10_000, np.random.default_rng(20261201))
print("1% worst simulated stress day:", dict(zip(profiles, np.quantile(days, 0.01, axis=0).round(4))))
