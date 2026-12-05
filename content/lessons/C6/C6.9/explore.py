# Explore: stress tests for the Iyer Family Trust, in US dollars. Nothing here is graded.
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq

scenario = "regime_change"      # a history from the library: bear, high_volatility, regime_change, rate_shock, liquidity_crisis
crash = {"equity": -0.35, "rates": -0.01, "BBB": 0.025, "B": 0.06, "sterling": -0.15, "gold": 0.15}
horizon = 63                    # business days for the reverse stress
stressed = False                # True: estimate the factor covariance on the bear and high-volatility days only

LIBRARY = {"bear": ("2023-11-08", "2026-02-10"), "high_volatility": ("2024-03-25", "2024-09-25"),
           "regime_change": ("2025-05-15", "2026-07-16"), "rate_shock": ("2024-08-21", "2025-01-08"),
           "liquidity_crisis": ("2024-10-30", "2024-12-23")}
positions = pd.read_csv("iyer_positions.csv")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
usd = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
usd["USD"] = 1.0
bonds = pd.read_csv("bonds.csv").set_index("bond_id")
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()


def back(d, months):
    k = d.month - 1 - months
    return date(d.year + k // 12, k % 12 + 1, d.day)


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
    return {"dirty": dirty, "D": np.sum(t * pv) / dirty / (1 + y / f), "T": t[-1], "rating": b.rating,
            "change": lambda dy: price(y + dy) / dirty - 1}


ccy = positions.set_index("holding")["currency"]
values, risk = {}, {}
for p in positions.itertuples():
    if p.kind == "share":
        values[p.holding] = p.quantity * closes[p.holding].iloc[-1] * usd[p.currency].iloc[-1]
    elif p.kind == "bond":
        risk[p.holding] = bond(bonds.loc[p.holding])
        values[p.holding] = p.quantity * risk[p.holding]["dirty"] / 100
    else:
        values[p.holding] = p.quantity * nav[p.holding].iloc[-1]
values = pd.Series(values)
total = values.sum()
shares = positions.loc[positions["kind"] == "share", "holding"].tolist()
beta = pd.Series({h: closes[h].pct_change().cov(index) / index.var() for h in shares})

# a historical scenario: the history's moves on today's holdings, currencies from the same dates
start, end = LIBRARY[scenario]
env = pd.read_parquet(f"{scenario}_prices.parquet").pivot(index="date", columns="ticker", values="close")
move = env.loc[end] / env.loc[start] - 1
fx = usd.loc[end] / usd.loc[start] - 1
shares_pnl = sum(values[h] * ((1 + move[h]) * (1 + fx[ccy[h]]) - 1) for h in shares)
bonds_pnl = 0.0
if scenario == "rate_shock":
    m = pd.read_csv("rate_shock_market.csv").set_index("date")
    d2 = m.loc[end, "yield_usd_2y"] - m.loc[start, "yield_usd_2y"]
    d10 = m.loc[end, "yield_usd_10y"] - m.loc[start, "yield_usd_10y"]
    bonds_pnl = sum(values[h] * r["change"](np.interp(r["T"], [2, 10], [d2, d10])) for h, r in risk.items())
print(f"{scenario}, {start} to {end}: shares USD {shares_pnl:,.0f}, bonds USD {bonds_pnl:,.0f}, "
      f"total {(shares_pnl + bonds_pnl) / total:.1%} of USD {total:,.0f}")

# the committee's crash, repriced
spread = {"AAA": 0.0, "BBB": crash["BBB"], "B": crash["B"]}
pnl = (sum(values[h] * ((1 + beta[h] * crash["equity"]) * (1 + (crash["sterling"] if ccy[h] == "GBP" else 0)) - 1) for h in shares)
       + sum(values[h] * r["change"](crash["rates"] + spread[r["rating"]]) for h, r in risk.items())
       + values["KGLD"] * crash["gold"])
print(f"crash: USD {pnl:,.0f} ({pnl / total:.1%})")

# reverse stress: a third, over the horizon
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
ten = curves[(curves["currency"] == "USD") & (curves["tenor"] == "10Y")].set_index("date")["yield"]
gold = pd.read_csv("commodities.csv", parse_dates=["date"]).query("commodity == 'gold'").set_index("date")["price_usd"]
factors = pd.DataFrame({"equity": index, "rates": ten.diff(), "sterling": usd["GBP"].pct_change(), "gold": gold.pct_change()}).dropna()
if stressed:
    regime = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"].reindex(factors.index)
    factors = factors[regime.isin(["bear", "high_volatility"])]
s = np.array([(values[shares] * beta).sum(), -sum(r["D"] * values[h] for h, r in risk.items()),
              values[ccy == "GBP"].sum(), values["KGLD"]])
S = factors.cov().to_numpy() * horizon
x = -(total / 3) * S @ s / (s @ S @ s)
k = (total / 3) / np.sqrt(s @ S @ s)
print(f"a third in {horizon} days: " + ", ".join(f"{n} {v:+.2%}" for n, v in zip(factors.columns, x)) + f"; k = {k:.2f}")
