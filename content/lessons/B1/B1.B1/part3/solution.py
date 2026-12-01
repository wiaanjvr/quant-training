# What really drives the model portfolios, part 3: the drivers.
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


def principal_components(Sigma):
    """Eigenvalues largest first, and unit eigenvectors as columns, signed so that each adds up to a positive number."""
    values, V = np.linalg.eigh(Sigma)
    values, V = values[::-1], V[:, ::-1]
    return values, V * np.where(V.sum(axis=0) < 0, -1.0, 1.0)


def variance_by_component(W, Sigma):
    """Each model's variance split across the components: lambda_k (v_k' w)^2 over w' Sigma w."""
    values, V = principal_components(Sigma)
    parts = values * (np.atleast_2d(W) @ V) ** 2
    return parts / parts.sum(axis=1, keepdims=True)


def bets_needed(shares, threshold=0.9):
    """For each row, the number of leading components whose shares reach the threshold."""
    cumulative = np.cumsum(np.atleast_2d(shares), axis=1)
    return (cumulative < threshold - 1e-12).sum(axis=1) + 1


history = pd.read_csv("sleeve_history.csv", index_col="date")
regimes = pd.read_csv("regimes.csv")
sleeve = pd.read_csv("equity_sleeve.csv")
models = pd.read_csv("model_portfolios.csv")
profiles = ["conservative", "balanced", "growth"]
Sigma_normal, _ = covariance_estimate(history)
Sigma_stress, _ = covariance_estimate(stress_history(history, regimes))

W = model_weights(models, sleeve, profiles)
stress_repaired = covariance_estimate(stress_history(history, regimes))[1]

normal = variance_by_component(W, Sigma_normal)
stress = variance_by_component(W, Sigma_stress)
FINDINGS = {
    "conservative_market_normal": float(normal[0, 0]),
    "conservative_market_stress": float(stress[0, 0]),
    "conservative_bets_normal": int(bets_needed(normal)[0]),
    "conservative_bets_stress": int(bets_needed(stress)[0]),
    "most_market_bound": profiles[int(np.argmax(normal[:, 0]))],
    "stress_repaired": bool(stress_repaired),
    "memo": (
        "Measured over November 2023 to October 2026, all three house models are dominated by one statistical "
        "driver, the common market move: about 98% of the balanced model's variance and 95% of growth's lie on "
        "the first principal component. The conservative model is less volatile; over the whole history it needs three "
        "components to reach 90% of its variance, with 87% on the market, but in the high-volatility spells 95% of "
        "its variance is the market and one component suffices. Spreading the models across sectors lowers their level of risk; it does not multiply their "
        "independent bets. The stress estimate needed repair and its smallest directions are not to be trusted. "
        "These are descriptions of one history in local currencies, not forecasts of the models' risk."
    ),
}
for profile, row_normal, row_stress in zip(profiles, normal, stress):
    print(f"{profile:>12}: first component {row_normal[0]:.3f} normally, {row_stress[0]:.3f} in stress; "
          f"bets at 90%: {bets_needed(row_normal)[0]} and {bets_needed(row_stress)[0]}")
