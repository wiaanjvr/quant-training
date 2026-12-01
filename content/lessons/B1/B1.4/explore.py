# Explore: the flagship balanced portfolio's risk. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
returns = navs[funds].pct_change(fill_method=None).iloc[1:]     # daily simple returns, one column per fund
X = returns.to_numpy()                                          # (782, 4): T days by n funds
w = np.array([0.40, 0.15, 0.35, 0.10])                          # the flagship weights, in the order of funds

Sigma = np.cov(X, rowvar=False)                                 # (4, 4), ddof=1
vols = np.sqrt(np.diag(Sigma))
naive = (w * vols).sum() * np.sqrt(252)
portfolio = np.sqrt(w @ Sigma @ w) * np.sqrt(252)
print("weighted sum of volatilities:", round(float(naive), 4))
print("portfolio volatility, sqrt(w' Sigma w):", round(float(portfolio), 4))
