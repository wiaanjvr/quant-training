# Explore: minimum variance, maximum Sharpe and how far the second moves. Nothing here is graded.
import cvxpy as cp
import numpy as np
import pandas as pd

funds = ["MWEI", "HAEF", "SGBE", "KGLD"]     # MWEF is in the files too
shift = {}                                   # e.g. {"HAEF": 0.01}: add this to a fund's expected return
long_only = True
rf = 0.03303                                 # latest USD 3M yield

mu = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(funds)
for fund, move in shift.items():
    mu[fund] += move
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
cov = nav[funds].pct_change().iloc[1:].cov() * 252
m, S, n = mu.to_numpy(), cov.to_numpy(), len(funds)


def sharpe(w):
    return (w @ m - rf) / np.sqrt(w @ S @ w)


def show(label, w):
    print(f"{label}: " + ", ".join(f"{f} {x:6.1%}" for f, x in zip(funds, w)) + f"  | Sharpe {sharpe(w):.3f}")


w = cp.Variable(n)
cp.Problem(cp.Minimize(cp.quad_form(w, S)), [cp.sum(w) == 1, w >= 0]).solve()
min_variance = w.value
show("minimum variance (long-only)", min_variance)

if long_only:
    y = cp.Variable(n)
    cp.Problem(cp.Minimize(cp.quad_form(y, S)), [(m - rf) @ y == 1, y >= 0]).solve()
    max_sharpe = y.value / y.value.sum()
    show("maximum Sharpe (long-only)", max_sharpe)
else:
    x = np.linalg.solve(S, m - rf)
    show("tangency (short positions allowed)", x / x.sum())
