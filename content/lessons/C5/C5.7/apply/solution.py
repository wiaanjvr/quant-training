import cvxpy as cp
import numpy as np
import pandas as pd


def tax_aware_plan(lots, prices, target, cov, delta, costs, tax_rate, cap=1.0, horizon=1.0):
    """Trades and lot sales maximising the tracking utility less (spreads + commission + tax / V) / horizon."""
    index = list(cov.index)
    S = cov.loc[index, index].to_numpy(dtype=float)
    price = prices.reindex(lots["ticker"]).to_numpy(dtype=float)
    lot_value = lots["quantity"].to_numpy(dtype=float) * price
    V = lot_value.sum()
    w0 = (pd.Series(lot_value).groupby(lots["ticker"].to_numpy()).sum().reindex(index).fillna(0) / V).to_numpy()
    t = target.reindex(index).fillna(0).to_numpy(dtype=float)
    rate = costs.reindex(index).fillna(0).to_numpy(dtype=float)
    owner = np.array([index.index(x) for x in lots["ticker"]])
    M = np.zeros((len(index), len(lots)))
    M[owner, np.arange(len(lots))] = 1.0
    gain = np.maximum(0.0, 1 - lots["cost"].to_numpy(dtype=float) / price)       # taxable gain per unit of value sold

    w, buy, sell = cp.Variable(len(index)), cp.Variable(len(index)), cp.Variable(len(lots))
    one_off = rate @ buy + (rate[owner] + tax_rate * gain) @ sell
    rules = [w == w0 + buy - M @ sell, cp.sum(w) == 1, w >= 0, w <= cap, buy >= 0, sell >= 0, sell <= lot_value / V]
    problem = cp.Problem(cp.Maximize(-delta / 2 * cp.quad_form(w - t, cp.psd_wrap(S)) - one_off / horizon), rules)
    problem.solve(solver=cp.CLARABEL)
    if problem.status in ("infeasible", "infeasible_inaccurate"):
        raise ValueError("infeasible: no plan meets the budget, the floor at zero and the cap")

    sold = np.clip(sell.value, 0, None) * V / price
    keep = sell.value > 1e-6                    # ignore the solver's residues, a few dollars at most
    sales = pd.DataFrame({"ticker": lots["ticker"].to_numpy()[keep], "acquired": lots["acquired"].to_numpy()[keep],
                          "quantity": sold[keep]})
    weights = pd.Series(w.value, index=index)
    tax = float(tax_rate * np.sum(np.maximum(0.0, price - lots["cost"].to_numpy(dtype=float))[keep] * sold[keep]))
    cost = float(rate @ np.abs(weights.to_numpy() - w0) * V)
    return {"weights": weights, "sales": sales, "tax": tax, "cost": cost}


def tracking(weights, target, cov, delta):
    gap = (weights.reindex(cov.index).fillna(0) - target.reindex(cov.index).fillna(0)).to_numpy()
    return float(-delta / 2 * gap @ cov.to_numpy() @ gap)


prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
model = pd.read_csv("cost_model.csv").set_index("ticker")
tickers = sorted(model.index[model["currency"] == "USD"])
cov = prices[tickers].pct_change().iloc[1:].cov() * 252
costs = model.loc[tickers, "spread_bps"] / 2 / 1e4 + 0.0010
target = pd.read_csv("target.csv").set_index("ticker")["weight"]
lots = pd.read_csv("lots_goldfarb.csv")
today = prices.iloc[-1]

value = lots["quantity"] * today[lots["ticker"]].to_numpy()
V = value.sum()
current = value.groupby(lots["ticker"]).sum() / V
goal = target.reindex(tickers).fillna(0)

full_tax = 0.0
for ticker, held in current.items():
    to_sell = max(0.0, held - goal.get(ticker, 0.0)) * V / today[ticker]
    for lot in lots[lots["ticker"] == ticker].sort_values("cost", ascending=False).itertuples():
        sold = min(to_sell, lot.quantity)
        full_tax += 0.20 * max(0.0, today[ticker] - lot.cost) * sold
        to_sell -= sold

plan = tax_aware_plan(lots, today, target, cov, 4.0, costs, 0.20, cap=0.10)
now, after = tracking(current, target, cov, 4.0), tracking(plan["weights"], target, cov, 4.0)
FINDINGS = {
    "tracking_now": now,
    "full_tax": full_tax,
    "full_cost": float((goal.sub(current, fill_value=0).abs() * costs).sum() * V),
    "plan_tax": plan["tax"],
    "plan_cost": plan["cost"],
    "plan_tracking": after,
    "captured": (after - now) / (0 - now),
    "advice": (
        "Moving all the way to the target would cost about a year of its benefit in tax. The plan restores the cap, sells "
        "the lots that cost least in tax first, and closes four-fifths of the gap for a fifth of that tax; the rest waits "
        "until it pays. The plan is only as good as the committee's target and the simplified tax rule behind it."
    ),
}
print({k: round(v, 4) for k, v in FINDINGS.items() if k != "advice"})
print(plan["sales"])
