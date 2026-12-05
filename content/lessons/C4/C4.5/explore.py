# Explore: the four funds' frontier, its tangency portfolio, and how far both move. Nothing here is graded.
import numpy as np
import pandas as pd

funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
nudge = {}                       # e.g. {"SGBE": -1}: move a fund's expected return by that many standard errors
cap = None                       # e.g. 0.6: for the constrained minimum-variance portfolio below

nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
returns = nav[funds].pct_change().iloc[1:]
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"].reindex(returns.index).mean()

mu = returns.mean() * 252
cov = returns.cov() * 252
years = len(returns) / 252
standard_error = np.sqrt(np.diag(cov)) / np.sqrt(years)
for fund, steps in nudge.items():
    mu[fund] += steps * standard_error[funds.index(fund)]

ones = np.ones(len(funds))
a = np.linalg.solve(cov, ones)                       # Sigma^-1 1
b = np.linalg.solve(cov, mu.to_numpy() - rf)         # Sigma^-1 (mu - rf)
gmv = a / a.sum()
print(f"condition number {np.linalg.cond(cov):,.0f}; r_f {rf:.4f}")
print("GMV weights", dict(zip(funds, gmv.round(3).tolist())), f"return {gmv @ mu:.4f}, volatility {np.sqrt(gmv @ cov @ gmv):.4f}")
if gmv @ mu > rf:
    tangency = b / b.sum()
    print("tangency weights", dict(zip(funds, tangency.round(2).tolist())), f"Sharpe {np.sqrt((mu - rf) @ b):.3f}")
else:
    print("no tangency portfolio: the minimum-variance return is below the risk-free rate")

if cap is not None:
    import cvxpy as cp
    w = cp.Variable(len(funds))
    cp.Problem(cp.Minimize(cp.quad_form(w, cov.to_numpy())), [cp.sum(w) == 1, w >= 0, w <= cap]).solve()
    print("long-only, capped minimum variance", dict(zip(funds, w.value.round(3).tolist())),
          f"volatility {np.sqrt(w.value @ cov.to_numpy() @ w.value):.4f}")
