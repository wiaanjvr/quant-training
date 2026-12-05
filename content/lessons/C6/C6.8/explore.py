# Explore: the Farrington family's currency, rate and credit risk, in sterling. Nothing here is graded.
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq

hedge = {}               # currency -> hedge ratio, for example {"ZAR": 1.0}
shock = 0.01             # a parallel rise in rand yields, as a decimal (0.01 is 100 bps)
recovery = 0.40          # share of face recovered on default

positions = pd.read_csv("farrington_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
usd = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
usd["USD"] = 1.0
gbp = usd.div(usd["GBP"], axis=0)                       # sterling price of one unit of each currency
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
y3 = curves[curves["tenor"] == "3M"].pivot(index="date", columns="currency", values="yield")
bonds = pd.read_csv("bonds.csv").set_index("bond_id")
bond_returns = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
pd_1y = pd.read_csv("rating_pd.csv").set_index("rating")["pd_1y"]


def back(d, months):
    m = d.month - 1 - months
    return date(d.year + m // 12, m % 12 + 1, d.day)


def bond(b, settle=date(2026, 10, 30)):
    f, mat = int(b.coupons_per_year), date.fromisoformat(b.maturity_date)
    dates = [mat]
    while back(dates[-1], 12 // f) > settle:
        dates.append(back(dates[-1], 12 // f))
    dates.reverse()
    w = (dates[0] - settle).days / (dates[0] - back(dates[0], 12 // f)).days
    t = (w + np.arange(len(dates))) / f
    cash = np.full(len(dates), 100 * b.coupon_rate / f)
    cash[-1] += 100
    price = lambda y: float(np.sum(cash * (1 + y / f) ** (-f * t)))
    dirty = b.clean_price + 100 * b.coupon_rate / f * (1 - w)
    y = brentq(lambda v: price(v) - dirty, -0.5, 2.0)
    pv = cash * (1 + y / f) ** (-f * t)
    return {"price": price, "dirty": dirty, "ytm": y, "D": np.sum(t * pv) / dirty / (1 + y / f),
            "C": np.sum(t * (t + 1 / f) * pv) / dirty / (1 + y / f) ** 2}


local, values, risk = {}, {}, {}
ccy = positions.set_index("holding")["currency"]
for p in positions.itertuples():
    if p.kind == "share":
        local[p.holding] = prices[p.holding].pct_change()
        values[p.holding] = p.quantity * prices[p.holding].iloc[-1] * gbp[p.currency].iloc[-1]
    else:
        risk[p.holding] = bond(bonds.loc[p.holding])
        local[p.holding] = bond_returns[p.holding]
        values[p.holding] = p.quantity * risk[p.holding]["dirty"] / 100 * gbp[p.currency].iloc[-1]
local, values = pd.DataFrame(local).dropna(), pd.Series(values)
w = values / values.sum()
move = gbp.pct_change().reindex(local.index)
returns = pd.DataFrame({h: local[h] if ccy[h] == "GBP" else
                        hedge.get(ccy[h], 0) * (local[h] + (y3["GBP"] - y3[ccy[h]]).reindex(local.index) / 252)
                        + (1 - hedge.get(ccy[h], 0)) * ((1 + local[h]) * (1 + move[ccy[h]]) - 1) for h in local})
cost = sum(w[ccy == c].sum() * h * (y3[c].iloc[-1] - y3["GBP"].iloc[-1]) for c, h in hedge.items())
print(f"GBP {values.sum():,.0f}; volatility {(returns @ w).std() * np.sqrt(252):.2%} with hedges {hedge or 'none'}; "
      f"hedge cost {cost:.2%} of wealth a year")

for name, r in risk.items():
    face = positions.set_index("holding").loc[name, "quantity"]
    v = values[name]
    exact = (r["price"](r["ytm"] + shock) / r["dirty"] - 1) * v
    approx = (-r["D"] * shock + 0.5 * r["C"] * shock ** 2) * v
    loss = pd_1y[bonds.loc[name, "rating"]] * (v - recovery * face * gbp["ZAR"].iloc[-1])
    print(f"{name}: DV01 GBP {r['D'] * v * 1e-4:,.0f}; +{shock * 1e4:.0f} bps repriced GBP {exact:,.0f}, by D and C "
          f"GBP {approx:,.0f}; expected loss GBP {loss:,.0f} a year")
