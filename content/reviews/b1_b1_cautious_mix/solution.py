import numpy as np
import pandas as pd


def bets(w, Sigma, threshold=0.9):
    """Shares of the portfolio's variance by principal component, and how many reach the threshold."""
    values, V = np.linalg.eigh(Sigma)
    values, V = values[::-1], V[:, ::-1]
    parts = values * (V.T @ np.asarray(w, dtype=float)) ** 2
    shares = parts / parts.sum()
    return shares, int((np.cumsum(shares) < threshold - 1e-12).sum()) + 1


navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
Sigma = navs[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change(fill_method=None).iloc[1:].cov().to_numpy()
for label, w in [("flagship", [0.40, 0.15, 0.35, 0.10]), ("cautious", [0.20, 0.05, 0.60, 0.15])]:
    shares, count = bets(w, Sigma)
    print(label, shares.round(3), "bets at 90%:", count)
