import numpy as np
import pandas as pd


def average_correlation(returns):
    """Average Pearson correlation over all distinct pairs of columns of a DataFrame of returns."""
    matrix = returns.corr().to_numpy()
    upper = np.triu_indices(matrix.shape[0], 1)
    return float(matrix[upper].mean())


def correlation_by_regime(returns, regimes):
    """Average pairwise correlation on each regime's days, as a Series indexed by regime name (alphabetical)."""
    labels = regimes.reindex(returns.index)
    names = sorted(labels.dropna().unique())
    return pd.Series({name: average_correlation(returns[labels == name]) for name in names})


def rolling_correlation(a, b, window):
    """Trailing `window`-day Pearson correlation of two return Series, aligned on date."""
    return a.rolling(window).corr(b)


prices = pd.read_csv("prices.csv", parse_dates=["date"])
returns = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
regimes = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
print(correlation_by_regime(returns, regimes).round(3))

funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
cpit = funds[funds["fund_id"] == "CPIT"].set_index("date")["nav"].pct_change()
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
rolling = rolling_correlation(cpit, index, 63)
print(f"CPIT and the index, 63-day correlation: from {rolling.min():.2f} to {rolling.max():.2f}")
