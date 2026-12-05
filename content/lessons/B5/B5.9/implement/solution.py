import numpy as np
import pandas as pd
from scipy import stats


def pseudo_observations(data):
    """Each value's average rank within its column, divided by n + 1."""
    x = np.asarray(data, dtype=float)
    return np.column_stack([stats.rankdata(x[:, j]) for j in range(x.shape[1])]) / (len(x) + 1)


def kendall_correlation(data):
    """Copula correlation matrix sin(pi tau / 2) from Kendall's tau of every pair of columns."""
    x = np.asarray(data, dtype=float)
    assets = x.shape[1]
    corr = np.eye(assets)
    for i in range(assets):
        for j in range(i + 1, assets):
            tau = stats.kendalltau(x[:, i], x[:, j])[0]
            corr[i, j] = corr[j, i] = np.sin(np.pi * tau / 2)
    return corr


def gaussian_copula(corr, n, rng):
    """Uniforms from a Gaussian copula: correlated normals through the normal cdf."""
    lower = np.linalg.cholesky(np.asarray(corr, dtype=float))
    normals = rng.standard_normal((n, lower.shape[0])) @ lower.T
    return stats.norm.cdf(normals)


def t_copula(corr, nu, n, rng):
    """Uniforms from a t copula: correlated normals over one shared sqrt(W / nu) per row, through the t cdf."""
    lower = np.linalg.cholesky(np.asarray(corr, dtype=float))
    normals = rng.standard_normal((n, lower.shape[0])) @ lower.T
    shared = rng.chisquare(nu, size=(n, 1))
    return stats.t.cdf(normals / np.sqrt(shared / nu), nu)


def t_tail_dependence(rho, nu):
    """Lower (and upper) tail dependence of a t copula."""
    if rho <= -1:
        return 0.0
    if rho >= 1:
        return 1.0
    return float(2 * stats.t.cdf(-np.sqrt((nu + 1) * (1 - rho) / (1 + rho)), nu + 1))


prices = pd.read_csv("prices.csv", parse_dates=["date"])
sectors = pd.read_csv("securities.csv").set_index("ticker")["sector"]
returns = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
sleeves = pd.DataFrame({name: returns[sectors.index[sectors == name]].mean(axis=1) for name in ("Financials", "Real Estate")})

corr = kendall_correlation(sleeves)
observed = int(np.all(pseudo_observations(sleeves) <= 0.05, axis=1).sum())
rng = np.random.default_rng(20261201)
gaussian = np.mean(np.all(gaussian_copula(corr, 200_000, rng) <= 0.05, axis=1)) * len(sleeves)
student = np.mean(np.all(t_copula(corr, 4, 200_000, rng) <= 0.05, axis=1)) * len(sleeves)
print(f"copula correlation {corr[0, 1]:.3f}; joint days at 5%: {observed} observed, "
      f"{gaussian:.1f} Gaussian, {student:.1f} t(4); tail dependence {t_tail_dependence(corr[0, 1], 4):.3f}")
