import math

import cvxpy as cp
import numpy as np
import pandas as pd


def liquidity_plan(lots, prices, target, cov, delta, costs, tax_rate, max_trade, cap=1.0, horizon=1.0):
    """The tax-aware plan with a limit on the value traded in each share today and caps by share."""
    index = list(cov.index)
    S = cov.loc[index, index].to_numpy(dtype=float)
    price = prices.reindex(lots["ticker"]).to_numpy(dtype=float)
    lot_value = lots["quantity"].to_numpy(dtype=float) * price
    V = lot_value.sum()
    w0 = (pd.Series(lot_value).groupby(lots["ticker"].to_numpy()).sum().reindex(index).fillna(0) / V).to_numpy()
    t = target.reindex(index).fillna(0).to_numpy(dtype=float)
    rate = costs.reindex(index).fillna(0).to_numpy(dtype=float)
    limit = max_trade.reindex(index).to_numpy(dtype=float) / V
    caps = cap.reindex(index).to_numpy(dtype=float) if isinstance(cap, pd.Series) else np.full(len(index), float(cap))
    owner = np.array([index.index(x) for x in lots["ticker"]])
    M = np.zeros((len(index), len(lots)))
    M[owner, np.arange(len(lots))] = 1.0
    gain = np.maximum(0.0, 1 - lots["cost"].to_numpy(dtype=float) / price)

    w, buy, sell = cp.Variable(len(index)), cp.Variable(len(index)), cp.Variable(len(lots))
    one_off = rate @ buy + (rate[owner] + tax_rate * gain) @ sell
    rules = [w == w0 + buy - M @ sell, cp.sum(w) == 1, w >= 0, w <= caps, buy >= 0, sell >= 0, sell <= lot_value / V,
             buy <= limit, M @ sell <= limit]
    problem = cp.Problem(cp.Maximize(-delta / 2 * cp.quad_form(w - t, cp.psd_wrap(S)) - one_off / horizon), rules)
    problem.solve(solver=cp.CLARABEL)
    if problem.status in ("infeasible", "infeasible_inaccurate"):
        raise ValueError("infeasible: the caps cannot be met within today's trade limits")

    keep = sell.value > 1e-6
    sold = np.clip(sell.value, 0, None) * V / price
    sales = pd.DataFrame({"ticker": lots["ticker"].to_numpy()[keep], "acquired": lots["acquired"].to_numpy()[keep],
                          "quantity": sold[keep]})
    weights = pd.Series(w.value, index=index)
    tax = float(tax_rate * np.sum(np.maximum(0.0, price - lots["cost"].to_numpy(dtype=float))[keep] * sold[keep]))
    return {"weights": weights, "sales": sales, "tax": tax, "cost": float(rate @ np.abs(weights.to_numpy() - w0) * V)}


def tracking(weights, target, cov, delta):
    gap = (weights.reindex(cov.index).fillna(0) - target.reindex(cov.index).fillna(0)).to_numpy()
    return float(-delta / 2 * gap @ cov.to_numpy() @ gap)


prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
model = pd.read_csv("cost_model.csv").set_index("ticker")
tickers = sorted(model.index[model["currency"] == "USD"])
cov = prices[tickers].pct_change().iloc[1:].cov() * 252
today = prices.iloc[-1][tickers]
target = pd.read_csv("target.csv").set_index("ticker")["weight"]
lots = pd.read_csv("lots_chen_whitfield.csv")
value = lots["quantity"] * today[lots["ticker"]].to_numpy()
V = value.sum()
current = (value.groupby(lots["ticker"]).sum() / V).reindex(tickers).fillna(0)

normal_costs = model.loc[tickers, "spread_bps"] / 2 / 1e4 + 0.0010
crisis_costs = model.loc[tickers, "crisis_spread_bps"] / 2 / 1e4 + 0.0010
normal_limit = 0.2 * model.loc[tickers, "volume"] * today
crisis_limit = 0.2 * model.loc[tickers, "crisis_volume"] * today

normal = liquidity_plan(lots, today, target, cov, 4.0, normal_costs, 0.20, normal_limit, cap=0.10)
try:
    liquidity_plan(lots, today, target, cov, 4.0, crisis_costs, 0.20, crisis_limit, cap=0.10)
    feasible = True
except ValueError:
    feasible = False
excess = (current - 0.10).clip(lower=0) * V
days = max(math.ceil(e / crisis_limit[t]) for t, e in excess.items() if e > 0)
day_one_caps = np.maximum(0.10, current - crisis_limit / V)
crisis = liquidity_plan(lots, today, target, cov, 4.0, crisis_costs, 0.20, crisis_limit, cap=day_one_caps)

FINDINGS = {
    "normal_turnover": float((normal["weights"] - current).abs().sum()),
    "normal_tax": normal["tax"],
    "crisis_feasible": feasible,
    "days_to_cap": days,
    "crisis_turnover": float((crisis["weights"] - current).abs().sum()),
    "crisis_tax": crisis["tax"],
    "crisis_tracking": tracking(crisis["weights"], target, cov, 4.0),
    "advice": (
        "On a crisis day the 10% cap cannot be restored at the desk's 20% participation: ALD takes two days. The first "
        "day's plan sells what the market allows, pays about the same tax because the forced sale carries it, and postpones "
        "most optional trades. Costs here are proportional, so forcing the sale would cost more than this model shows."
    ),
}
print({k: v for k, v in FINDINGS.items() if k != "advice"})
