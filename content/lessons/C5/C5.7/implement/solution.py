import cvxpy as cp
import pandas as pd


def tracking_utility(weights, target, cov, delta):
    """-delta/2 (w - t)' Sigma (w - t), a certainty-equivalent return a year; missing tickers hold zero."""
    index = cov.index
    gap = (weights.reindex(index).fillna(0) - target.reindex(index).fillna(0)).to_numpy(dtype=float)
    return float(-delta / 2 * gap @ cov.loc[index, index].to_numpy(dtype=float) @ gap)


def trading_cost(current, proposed, costs):
    """Sum of one-way costs times the value traded in each share, as a decimal of the account's value."""
    traded = proposed.sub(current, fill_value=0).abs()
    return float((traded * costs.reindex(traded.index)).sum())


def cost_aware_weights(current, target, cov, delta, costs, cap=1.0, max_turnover=None, horizon=1.0):
    """Maximise the tracking utility less one-way costs over the horizon: fully invested, long-only, at most cap."""
    index = cov.index
    S = cov.loc[index, index].to_numpy(dtype=float)
    w0 = current.reindex(index).fillna(0).to_numpy(dtype=float)
    t = target.reindex(index).fillna(0).to_numpy(dtype=float)
    rate = costs.reindex(index).fillna(0).to_numpy(dtype=float)
    n = len(index)
    w, buy, sell = cp.Variable(n), cp.Variable(n), cp.Variable(n)
    rules = [w == w0 + buy - sell, cp.sum(w) == 1, w >= 0, w <= cap, buy >= 0, sell >= 0]
    if max_turnover is not None:
        rules.append(cp.sum(buy) + cp.sum(sell) <= max_turnover)
    objective = -delta / 2 * cp.quad_form(w - t, cp.psd_wrap(S)) - rate @ (buy + sell) / horizon
    problem = cp.Problem(cp.Maximize(objective), rules)
    problem.solve()
    if problem.status in ("infeasible", "infeasible_inaccurate"):
        raise ValueError("infeasible: no plan meets the cap, the budget and the turnover limit together")
    return pd.Series(w.value, index=index)


prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
model = pd.read_csv("cost_model.csv").set_index("ticker")
tickers = sorted(model.index[model["currency"] == "USD"])
cov = prices[tickers].pct_change().iloc[1:].cov() * 252
costs = model.loc[tickers, "spread_bps"] / 2 / 1e4 + 0.0010
target = pd.read_csv("target.csv").set_index("ticker")["weight"]
lots = pd.read_csv("lots_goldfarb.csv")
value = lots["quantity"] * prices.iloc[-1][lots["ticker"]].to_numpy()
V = value.sum()
current = value.groupby(lots["ticker"]).sum() / V

print(f"tracking utility now {tracking_utility(current, target, cov, 4.0):.4%}")
for limit in (None, 0.2):
    plan = cost_aware_weights(current, target, cov, 4.0, costs, cap=0.10, max_turnover=limit)
    print(f"limit {limit}: tracking {tracking_utility(plan, target, cov, 4.0):.4%}, "
          f"turnover {plan.sub(current, fill_value=0).abs().sum():.3f}, cost USD {trading_cost(current, plan, costs) * V:,.0f}")
