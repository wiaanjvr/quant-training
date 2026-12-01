# Explore: a fund against its market. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
navs = funds.pivot(index="date", columns="fund_id", values="nav")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]

returns = navs.pct_change().dropna()
market = index.pct_change().dropna().reindex(returns.index)
haef = returns["HAEF"]                                   # Halberd Active Equity, daily simple returns

X = np.column_stack([np.ones(len(market)), market])     # a column of ones, then the market
coef, *_ = np.linalg.lstsq(X, haef.to_numpy(), rcond=None)
residuals = haef.to_numpy() - X @ coef
r2 = 1 - (residuals**2).sum() / ((haef - haef.mean()) ** 2).sum()
print(f"{len(haef)} days: a = {coef[0]:.6f} a day ({252 * coef[0]:.4f} a year), beta = {coef[1]:.4f}, R-squared = {r2:.4f}")
