# Explore: the Beaumont family's concentration and liquidity. Nothing here is graded.
import math

import numpy as np
import pandas as pd
from scipy import stats

participation = 0.20     # share of the average daily volume the desk may take each day
market = "today"         # "today" (v1 volumes and the desk's spreads) or "crisis" (liquidity_crisis, 20 days to 2025-01-29)
sell_bmh = 0             # Beaumont Hotels shares sold now and put into MWEI

positions = pd.read_csv("beaumont_positions.csv")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
prices = pd.concat([closes, navs], axis=1)
if market == "today":
    volume = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="volume")
    spread = pd.read_csv("spreads.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="spread_bps")
else:
    env = pd.read_parquet("liquidity_crisis_prices.parquet")
    env = env[env["date"] <= "2025-01-29"]
    volume = env.pivot(index="date", columns="ticker", values="volume")
    spread = env.pivot(index="date", columns="ticker", values="spread_bps")

quantity = positions.set_index("holding")["quantity"].astype(float)
if sell_bmh:
    quantity["MWEI"] += sell_bmh * prices["BMH"].iloc[-1] / prices["MWEI"].iloc[-1]
    quantity["BMH"] -= sell_bmh
liquid = positions[positions["kind"] != "private"]["holding"].tolist()
values = prices[liquid].iloc[-1] * quantity[liquid]
private = positions[positions["kind"] == "private"].set_index("holding")["last_value"]
everything = pd.concat([values, private])
weights = everything / everything.sum()
print(f"value USD {everything.sum():,.0f}; HHI {np.sum(weights ** 2):.3f}, effective holdings {1 / np.sum(weights ** 2):.2f}, "
      f"largest {weights.max():.1%}")

returns = prices[liquid].pct_change().iloc[1:]
cov = returns.cov().to_numpy()
daily_vol = returns.std()
days, cost = {}, {}
for name, kind in positions.set_index("holding").loc[liquid, "kind"].items():
    if kind == "share":
        adv = volume[name].iloc[-20:].mean()
        days[name] = math.ceil(quantity[name] / (participation * adv))
        slice_ = quantity[name] / days[name]
        cost[name] = values[name] * (0.5 * spread[name].iloc[-20:].mean() / 1e4 + daily_vol[name] * math.sqrt(slice_ / adv))
    else:
        days[name], cost[name] = 1, 0.0          # ETFs and ETCs: creation and redemption (C1.7)
d = np.array([days[n] for n in liquid])
print("days to liquidate", days)

z = stats.norm.ppf(0.99)
x0 = values.to_numpy()
total = sum((x0 * np.maximum(0, (d - k + 1) / d)) @ cov @ (x0 * np.maximum(0, (d - k + 1) / d)) for k in range(1, d.max() + 1))
var_1d = z * math.sqrt(x0 @ cov @ x0)
lvar = z * math.sqrt(total) + sum(cost.values())
print(f"1-day 99% VaR USD {var_1d:,.0f}; liquidity-adjusted USD {lvar:,.0f} ({lvar / var_1d:.1f} times); "
      f"cost of the sale USD {sum(cost.values()):,.0f}")
profile = {D: sum(values[n] * min(1.0, D / days[n]) for n in liquid) / everything.sum() for D in (1, 5, 21, 63, 126)}
print("share of the family sold within", {D: f"{p:.1%}" for D, p in profile.items()})
