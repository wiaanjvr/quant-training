# Assessment: the committee pack in three products.
import numpy as np
import pandas as pd


def account_history(X, W):
    """Every account's return on every day under fixed weights: (T, n) @ (n, m) = (T, m)."""
    return X @ W.T


def sector_weights(W, S):
    """Every account's weight in every sector: (m, n) @ (n, k) = (m, k)."""
    return W @ S


def sector_contributions(W, r, S):
    """Each account's return on one day, broken down by sector: position contributions W * r, then summed by S."""
    return (W * r) @ S


prices = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")
tickers = list(prices.columns)
X = prices.pct_change(fill_method=None).iloc[1:].to_numpy()
values = pd.read_csv("holdings.csv").pivot(index="account_id", columns="ticker", values="market_value")
accounts = list(values.index)
values = values.reindex(columns=tickers).fillna(0.0).to_numpy()
W = values / values.sum(axis=1, keepdims=True)
securities = pd.read_csv("securities.csv")
sector_of = dict(zip(securities["ticker"], securities["sector"]))
sectors = sorted(set(securities["sector"]))
S = np.array([[1.0 if sector_of[t] == name else 0.0 for name in sectors] for t in tickers])

history = account_history(X, W)
worst = int(np.argmin(X.mean(axis=1)))
breakdown = sector_contributions(W, X[worst], S)
i = accounts.index("ACC0027")
print("history", history.shape, "| ACC0027 on the worst day:", round(float(history[worst, i]), 4))
print({name: round(float(c), 4) for name, c in zip(sectors, breakdown[i]) if c != 0})
