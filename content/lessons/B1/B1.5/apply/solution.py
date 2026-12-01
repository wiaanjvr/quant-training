# Ingrid's question: sleeve_covariance, riskiest_combination, share_of_variance and as_portfolio.
import numpy as np
import pandas as pd


def sleeve_covariance(prices, tickers):
    """The daily sample covariance matrix of the tickers' simple returns, in the order given."""
    closes = prices.pivot(index="date", columns="ticker", values="close")[tickers]
    return closes.pct_change(fill_method=None).iloc[1:].cov().to_numpy()


def riskiest_combination(Sigma):
    """The largest eigenvalue and its unit eigenvector, signed so that its entries add up to a positive number."""
    values, vectors = np.linalg.eigh(Sigma)        # ascending: the largest is last
    v = vectors[:, -1]
    return float(values[-1]), (v if v.sum() > 0 else -v)


def share_of_variance(Sigma):
    """The largest eigenvalue as a fraction of the total variance, the trace."""
    return float(np.linalg.eigvalsh(Sigma)[-1] / np.trace(Sigma))


def as_portfolio(v):
    """A combination rescaled into weights that add up to one; long-short combinations are refused."""
    total = float(np.sum(v))
    if abs(total) < 1e-8:
        raise ValueError("the entries add up to zero: a long-short bet, not a portfolio")
    return np.asarray(v, dtype=float) / total


prices = pd.read_csv("prices.csv")
tickers = list(pd.read_csv("equity_sleeve.csv")["ticker"])
Sigma = sleeve_covariance(prices, tickers)
variance, v = riskiest_combination(Sigma)
weights = as_portfolio(v)
print("top eigenvalue:", variance, "| share of total variance:", round(share_of_variance(Sigma), 4))
print("as a portfolio, annualised volatility:", round(float(np.sqrt(weights @ Sigma @ weights * 252)), 4))
print("largest weights:", sorted(zip(weights.round(4), tickers))[-5:])
