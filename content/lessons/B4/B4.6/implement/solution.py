import numpy as np
import pandas as pd
from scipy import stats


def pearson(x, y):
    """Sample Pearson correlation of two equal-length sequences."""
    dx = np.asarray(x, dtype=float) - np.mean(np.asarray(x, dtype=float))
    dy = np.asarray(y, dtype=float) - np.mean(np.asarray(y, dtype=float))
    return float((dx * dy).sum() / np.sqrt((dx**2).sum() * (dy**2).sum()))


def spearman(x, y):
    """Spearman's rank correlation: Pearson's correlation of the average ranks."""
    return pearson(stats.rankdata(x), stats.rankdata(y))


def correlation_interval(r, n, level=0.95):
    """Two-sided Fisher interval (low, high) for a correlation r from n independent pairs."""
    centre = np.arctanh(r)
    half = stats.norm.ppf(1 - (1 - level) / 2) / np.sqrt(n - 3)
    return float(np.tanh(centre - half)), float(np.tanh(centre + half))


prices = pd.read_csv("prices.csv", parse_dates=["date"])
stc = prices[prices["ticker"] == "STC"].set_index("date")["close"]
commodities = pd.read_csv("commodities.csv", parse_dates=["date"])
brent = commodities[commodities["commodity"] == "brent"].set_index("date")["price_usd"]
stc_returns, brent_returns = stc.pct_change().dropna(), brent.pct_change().dropna()

r = pearson(stc_returns, brent_returns)
print(f"levels {pearson(stc, brent):.3f}; returns: Pearson {r:.3f}, Spearman {spearman(stc_returns, brent_returns):.3f}")
print("95% interval for the return correlation:", correlation_interval(r, len(stc_returns)))
