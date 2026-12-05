# Explore: where a portfolio's risk comes from, and equal risk contribution. Nothing here is graded.
import numpy as np
import pandas as pd

weights = {"MWEI": 0.6, "SGBE": 0.4, "KGLD": 0.0}   # capital weights; they are scaled to sum to one
use_stress = False                                  # True: measure risk on C4.3's stress days only

funds = ["MWEI", "SGBE", "KGLD"]
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
returns = nav[funds].pct_change().iloc[1:]
regimes = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
stress = regimes.reindex(returns.index).isin(["bear", "high_volatility"])
cov = (returns[stress] if use_stress else returns).cov() * 252
S = cov.to_numpy()

w = pd.Series(weights).reindex(funds).fillna(0.0)
w = (w / w.sum()).to_numpy()
vol = np.sqrt(w @ S @ w)
marginal = S @ w / vol
share = w * marginal / vol
print(f"volatility {vol:.2%}" + (" (stress days)" if use_stress else ""))
print(pd.DataFrame({"weight": w, "marginal": marginal, "share": share}, index=funds).round(4))

# equal risk contribution by Newton's method on 1/2 y'Sy - (1/n) sum(log y)
n = len(S)
y = 1 / np.sqrt(np.diag(S))
for _ in range(50):
    step = np.linalg.solve(S + np.diag(1 / (n * y ** 2)), S @ y - 1 / (n * y))
    y = y - step
erc = y / y.sum()
print("equal risk contribution:", dict(zip(funds, erc.round(4))))
