import numpy as np
import pandas as pd
from scipy import optimize, stats


def kde(data, points, bandwidth):
    """Gaussian kernel density estimate at each point: the average of normal densities centred on the data."""
    data = np.asarray(data, dtype=float)
    points = np.asarray(points, dtype=float)
    standardised = (points[:, None] - data[None, :]) / bandwidth
    return stats.norm.pdf(standardised).sum(axis=1) / (len(data) * bandwidth)


def kde_cdf(data, points, bandwidth):
    """The KDE's cdf at each point: the average of normal cdfs centred on the data."""
    data = np.asarray(data, dtype=float)
    points = np.asarray(points, dtype=float)
    return stats.norm.cdf((points[:, None] - data[None, :]) / bandwidth).mean(axis=1)


def silverman_bandwidth(data):
    """Silverman's rule of thumb: 0.9 min(sd, IQR / 1.34) n^(-1/5), sd with ddof=1."""
    data = np.asarray(data, dtype=float)
    iqr = np.quantile(data, 0.75) - np.quantile(data, 0.25)
    return float(0.9 * min(data.std(ddof=1), iqr / 1.34) * len(data) ** -0.2)


def kde_quantile(data, q, bandwidth):
    """The value at which the KDE's cdf equals q, by root-finding."""
    data = np.asarray(data, dtype=float)
    low, high = data.min() - 10 * bandwidth, data.max() + 10 * bandwidth
    objective = lambda x: kde_cdf(data, [x], bandwidth)[0] - q
    width = data.max() - data.min() + 20 * bandwidth
    while objective(low) >= 0:
        width *= 2
        low = data.min() - width
    while objective(high) <= 0:
        width *= 2
        high = data.max() + width
    return float(optimize.brentq(objective, low, high, xtol=1e-12))


prices = pd.read_csv("prices.csv", parse_dates=["date"])
holdings = pd.read_csv("holdings.csv")
book = holdings[holdings["account_id"] == "ACC0053"].set_index("ticker")["market_value"]
weights = book / book.sum()
closes = prices.pivot(index="date", columns="ticker", values="close")[weights.index]
okafor = (closes.pct_change().dropna() @ weights).to_numpy()

bandwidth = silverman_bandwidth(okafor)
print(f"Okafor trust: {len(okafor)} days, Silverman's bandwidth {bandwidth:.5f}")
print(f"P(day worse than -2%) = {kde_cdf(okafor, [-0.02], bandwidth)[0]:.4f}, "
      f"1% quantile = {kde_quantile(okafor, 0.01, bandwidth):.4f}")
