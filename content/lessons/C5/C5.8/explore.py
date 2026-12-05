# Explore: rebalancing policies for a model portfolio, simulated by the firm's reference rules. Nothing here is graded.
import numpy as np
import pandas as pd

model = "balanced"                                   # "cautious", "balanced", "growth" or "flagship"
policy = {"kind": "calendar", "every": "M"}          # or {"kind": "band", "band": 0.05, "to": "target"} / "to": "edge"
cost_bps = 10                                        # cost per unit of turnover, in basis points

MODELS = {"cautious": {"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "balanced": {"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10},
          "growth": {"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05},
          "flagship": {"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}}
targets = pd.Series(MODELS[model])
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
returns = nav[list(targets.index)].pct_change().iloc[1:]
t, r = targets.to_numpy(), returns.to_numpy()
ends = set(pd.Series(returns.index, index=returns.index).groupby(returns.index.to_period(policy.get("every", "M"))).max())

w, pending = np.zeros(len(t)), t.copy()
gross, net, turnover, trade_days = [], [], [], []
for i, date in enumerate(returns.index):
    traded = np.abs(pending - w).sum() if pending is not None else 0.0
    if pending is not None:
        w, pending = pending, None
    g = w @ r[i]
    gross.append(g)
    net.append(g - traded * cost_bps / 1e4)
    turnover.append(traded)
    w = w * (1 + r[i]) / (1 + net[-1])
    if i == len(r) - 1:
        break
    if policy["kind"] == "calendar":
        pending = t.copy() if date in ends else None
    else:
        share = w / w.sum()
        deviation = np.abs(share - t).max()
        if deviation > policy["band"]:
            pending = t.copy() if policy["to"] == "target" else t + (share - t) * policy["band"] / deviation
            trade_days.append(date.date())

gross, net, turnover = np.array(gross), np.array(net), np.array(turnover)
cost = (gross[1:] - net[1:]).mean() * 252
tracking_error = np.std(gross - r @ t, ddof=1) * np.sqrt(252)
print(f"{model}, {policy}, {cost_bps} bp")
print(f"cost {cost * 1e4:.2f} bp a year | tracking error {tracking_error:.2%} | trades {(turnover[1:] > 0).sum()} | "
      f"turnover {turnover[1:].sum() / (len(r) / 252):.3f} a year | loss {cost + 2 * tracking_error ** 2:.6f}")
if trade_days:
    print("band trades decided on:", trade_days[:8], "..." if len(trade_days) > 8 else "")
