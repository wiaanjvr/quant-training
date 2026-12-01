# Assessment: how much of a portfolio is the market?
import numpy as np
import pandas as pd


def variance_by_direction(w, Sigma):
    """lambda_k (v_k' w)^2 for every eigenvector, largest eigenvalue first; the parts add up to w' Sigma w."""
    values, V = np.linalg.eigh(Sigma)
    values, V = values[::-1], V[:, ::-1]
    return values * (V.T @ np.asarray(w, dtype=float)) ** 2


def market_share(w, Sigma):
    """The fraction of the portfolio's variance along the top eigenvector."""
    w = np.asarray(w, dtype=float)
    return float(variance_by_direction(w, Sigma)[0] / (w @ Sigma @ w))


def least_risky(Sigma):
    """The smallest eigenvalue and a unit eigenvector for it."""
    values, V = np.linalg.eigh(Sigma)
    return float(values[0]), V[:, 0]


tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")[tickers]
Sigma = closes.pct_change(fill_method=None).iloc[1:].cov().to_numpy()

equal = np.full(len(tickers), 1 / len(tickers))
account = pd.read_csv("holdings.csv").query("account_id == 'ACC0040'").set_index("ticker")["market_value"]
pemberton = account.reindex(tickers).fillna(0.0).to_numpy()
pemberton = pemberton / pemberton.sum()
print("market share, equal weights:", round(market_share(equal, Sigma), 3))
print("market share, ACC0040:", round(market_share(pemberton, Sigma), 3))
variance, v = least_risky(Sigma)
print("least risky, annualised volatility:", round(float(np.sqrt(variance * 252)), 4))
