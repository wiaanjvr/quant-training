import numpy as np
import pandas as pd


def average_variance_covariance(cov):
    """Mean of the diagonal, and mean of the entries off the diagonal."""
    matrix = np.asarray(cov, dtype=float)
    n = len(matrix)
    return float(np.trace(matrix) / n), float((matrix.sum() - np.trace(matrix)) / (n * (n - 1)))


def diversification_curve(cov, sizes):
    """Volatility of an equal-weighted portfolio of n typical assets, for each n in sizes."""
    variance, covariance = average_variance_covariance(cov)
    return pd.Series({n: float(np.sqrt(variance / n + (1 - 1 / n) * covariance)) for n in sizes})


def effective_holdings(weights):
    """One over the sum of squared weights, after scaling them to sum to one."""
    w = np.asarray(weights, dtype=float)
    w = w / w.sum()
    return float(1 / np.sum(w**2))


def effective_bets(weights, cov):
    """One over the sum of squared variance shares along the principal components of cov."""
    w = weights.reindex(cov.index).to_numpy(dtype=float)
    w = w / w.sum()
    sigma = cov.to_numpy(dtype=float)
    values, vectors = np.linalg.eigh(sigma)
    shares = values * (vectors.T @ w) ** 2 / (w @ sigma @ w)
    return float(1 / np.sum(shares**2))


holdings = pd.read_csv("venter_holdings.csv").set_index("ticker")
returns = pd.read_csv("zar_monthly_closes.csv", parse_dates=["date"]).set_index("date").pct_change().iloc[1:]
cov = returns.cov() * 12
print(f"effective holdings {effective_holdings(holdings['value_zar']):.1f}, "
      f"effective bets {effective_bets(holdings['value_zar'], cov):.2f}")
