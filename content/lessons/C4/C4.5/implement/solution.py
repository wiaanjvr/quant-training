import numpy as np
import pandas as pd


def min_variance_weights(cov):
    """Global minimum-variance weights, Sigma^-1 1 scaled to sum to one."""
    x = np.linalg.solve(cov.to_numpy(dtype=float), np.ones(len(cov)))
    return pd.Series(x / x.sum(), index=cov.index)


def _solves(mu, cov):
    sigma = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    means = mu.to_numpy(dtype=float)
    inv_ones = np.linalg.solve(sigma, np.ones(len(means)))       # Sigma^-1 1
    inv_mu = np.linalg.solve(sigma, means)                       # Sigma^-1 mu
    return sigma, means, inv_ones, inv_mu


def frontier_weights(mu, cov, target):
    """Minimum-variance weights with expected return `target` (fully invested, shorting allowed)."""
    _, means, inv_ones, inv_mu = _solves(mu, cov)
    A, B, C = inv_ones.sum(), inv_mu.sum(), means @ inv_mu
    D = A * C - B**2
    lam, gamma = (C - B * target) / D, (A * target - B) / D
    return pd.Series(lam * inv_ones + gamma * inv_mu, index=mu.index)


def tangency_weights(mu, cov, rf):
    """Tangency (maximum Sharpe) weights; ValueError when the minimum-variance return is not above rf."""
    sigma, means, inv_ones, inv_mu = _solves(mu, cov)
    gmv_return = inv_mu.sum() / inv_ones.sum()
    if gmv_return <= rf:
        raise ValueError(f"no tangency portfolio: the minimum-variance return {gmv_return:.4f} is not above rf {rf:.4f}")
    x = np.linalg.solve(sigma, means - rf)
    return pd.Series(x / x.sum(), index=mu.index)


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
returns = nav[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().iloc[1:]
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
usd_3m = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"]
mu, cov, rf = returns.mean() * 252, returns.cov() * 252, float(usd_3m.reindex(returns.index).mean())
print(min_variance_weights(cov).round(4).to_dict())
print(tangency_weights(mu, cov, rf).round(4).to_dict())
