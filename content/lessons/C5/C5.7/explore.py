# Explore: how far the Goldfarbs should move towards the committee's target, net of spreads and tax. Not graded.
import cvxpy as cp
import numpy as np
import pandas as pd

tax_rate = 0.20        # the family's rate on the positive gain of each lot sold
horizon = 1.0          # years over which one-off costs are set against the annual tracking utility
max_turnover = None    # a limit on sum |w - w0|, or None
crisis = False         # True: trade at the liquidity crisis's spreads
delta = 4.0
cap = 0.10

prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
target = pd.read_csv("target.csv").set_index("ticker")["weight"]
tickers = sorted(set(target.index) | set(pd.read_csv("cost_model.csv").query("currency == 'USD'")["ticker"]))
cov = prices[tickers].pct_change().iloc[1:].cov().to_numpy() * 252
model = pd.read_csv("cost_model.csv").set_index("ticker").loc[tickers]
costs = (model["crisis_spread_bps" if crisis else "spread_bps"] / 2 / 1e4 + 0.0010).to_numpy()

lots = pd.read_csv("lots_goldfarb.csv")
price = prices[tickers].iloc[-1]
lots["value"] = lots["quantity"] * price[lots["ticker"]].to_numpy()
V = lots["value"].sum()
w0 = (lots.groupby("ticker")["value"].sum().reindex(tickers).fillna(0) / V).to_numpy()
t = target.reindex(tickers).fillna(0).to_numpy()
lot_of = np.array([tickers.index(x) for x in lots["ticker"]])
gain = np.maximum(0.0, 1 - lots["cost"].to_numpy() / price[lots["ticker"]].to_numpy())   # gain per unit of value sold
M = np.zeros((len(tickers), len(lots)))
M[lot_of, np.arange(len(lots))] = 1.0

w, buy, sell = cp.Variable(len(tickers)), cp.Variable(len(tickers)), cp.Variable(len(lots))
tracking = -delta / 2 * cp.quad_form(w - t, cp.psd_wrap(cov))
one_off = costs @ buy + (costs[lot_of] + tax_rate * gain) @ sell
rules = [w == w0 + buy - M @ sell, cp.sum(w) == 1, w >= 0, w <= cap, buy >= 0, sell >= 0, sell <= lots["value"].to_numpy() / V]
if max_turnover is not None:
    rules.append(cp.sum(buy) + cp.sum(sell) <= max_turnover)
problem = cp.Problem(cp.Maximize(tracking - one_off / horizon), rules)
problem.solve(solver=cp.CLARABEL)


def track(x):
    d = x - t
    return -delta / 2 * d @ cov @ d


if problem.status != "optimal":
    print(f"The solver reports {problem.status}: no plan meets every rule.")
else:
    x = w.value
    print(f"account USD {V:,.0f}; tracking utility now {track(w0):.2%} a year")
    print(f"plan: turnover {np.abs(x - w0).sum():.3f}, tracking after {track(x):.2%}, "
          f"tax USD {tax_rate * (gain @ sell.value) * V:,.0f}, spreads and commission USD {(costs @ np.abs(x - w0)) * V:,.0f}")
    trades = pd.Series((x - w0) * V, index=tickers).round(-3)
    print("trades (USD):", trades[trades.abs() >= 1000].to_dict())
