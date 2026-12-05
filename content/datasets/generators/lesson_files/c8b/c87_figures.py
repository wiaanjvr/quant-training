"""Every figure C8.7 quotes: the value-and-reversal portfolio gross and net, break-even, capacity; the founder portfolio."""
import numpy as np
import pandas as pd

import c8bref as ref

P = ref.panel("research_panel.parquet")
R = ref.returns_table(P)
RF = ref.monthly_rf(R.index)
LIQ = ref.liquidity()
dates = sorted(P["date"].unique())
decision_of_row = dict(zip(R.index, dates))  # the row earned over the month after each formation date

vr, scored = ref.value_reversal(P, R)
print("first decision", vr["date"].min().date(), "names", vr.groupby("date").size().describe().round(1).to_dict())
W = ref.long_to_wide(vr)
gross = ref.backtest(W, R, 0.0, risk_free=RF, periods_per_year=12)
bench = ref.backtest(ref.long_to_wide(ref.equal_weight_all(P)), R, 0.0, risk_free=RF, periods_per_year=12)
first_row = R.index[R.index > vr["date"].min()][0]
months = R.index[R.index >= first_row]
print("months", len(months), months[0].date(), months[-1].date())
act = (gross["net"] - bench["net"]).loc[months]
G = 12 * act.mean()
turn = gross["turnover"].loc[months]
print(f"gross active {G:.4f} t {act.mean() / act.std(ddof=1) * np.sqrt(len(act)):.2f}; mean monthly turnover {turn.mean():.4f} (first {turn.iloc[0]:.3f}); after first {turn.iloc[1:].mean():.4f}")
be = G / (12 * turn.mean()) * 1e4
print(f"break-even bps per unit traded {be:.2f}")
held_caps = vr.merge(P[["date", "company_id", "mcap"]], on=["date", "company_id"])
print("median mcap held", held_caps.groupby("date")["mcap"].median().median(), "universe", P.groupby("date")["mcap"].median().median())
liq_held = vr.merge(LIQ, on=["date", "company_id"])
print("held median spread", liq_held["spread_bps"].median(), "universe median spread", LIQ["spread_bps"].median())
trades = ref.trades_from(gross, R)
for aum in (10, 25, 50, 100, 250, 1000):
    by, t = ref.trade_costs(trades.loc[months], decision_of_row, LIQ, aum)
    cost = by["cost"].reindex(months).fillna(0.0)
    net_act = act - cost
    F = 12 * by["fixed"].reindex(months).fillna(0).mean()
    k = 12 * by["impact_unit"].reindex(months).fillna(0).mean()
    avg_bps = (t["cost"].sum() / t["trade"].abs().sum()) * 1e4
    cap = ((G - F) / k) ** 2 if G > F else 0.0
    print(f"AUM {aum}: annual cost {12 * cost.mean():.4f} (fixed {F:.4f}, impact {k * np.sqrt(aum):.4f}); avg bps per unit {avg_bps:.2f}; "
          f"net active {12 * net_act.mean():.4f} t {net_act.mean() / net_act.std(ddof=1) * np.sqrt(len(net_act)):.2f}; capacity {cap:.1f}")
# participation: share of trades above 10% of ADV at 100m
by, t = ref.trade_costs(trades.loc[months], decision_of_row, LIQ, 100)
t["part"] = t["trade"].abs() * 100 / t["adv_usd_m"]
print("median participation at 100m", t["part"].median(), "share >10%", (t["part"] > 0.1).mean())
# stressed liquidity
by, t = ref.trade_costs(trades.loc[months], decision_of_row, LIQ, 100, spread_mult=4.0, adv_mult=0.42)
print("stressed annual cost at 100m", 12 * by["cost"].reindex(months).fillna(0).mean())

print("== founder portfolio")
S = ref.panel()
ft = ref.quintile_top(S, "score")
fg = ref.backtest(ref.long_to_wide(ft), R, 0.0, risk_free=RF, periods_per_year=12)
fmonths = R.index
fact = fg["net"] - bench["net"]
FG = 12 * fact.mean()
ftrades = ref.trades_from(fg, R)
fturn = fg["turnover"]
print(f"founder gross active {FG:.4f}; turnover {fturn.mean():.4f}, after first {fturn.iloc[1:].mean():.4f}; break-even {FG / (12 * fturn.mean()) * 1e4:.2f}")
for aum in (100, 1000):
    by, t = ref.trade_costs(ftrades, decision_of_row, LIQ, aum)
    cost = by["cost"].reindex(fmonths).fillna(0.0)
    F = 12 * by["fixed"].reindex(fmonths).fillna(0).mean()
    k = 12 * by["impact_unit"].reindex(fmonths).fillna(0).mean()
    cap = ((FG - F) / k) ** 2 if FG > F else 0.0
    print(f"founder AUM {aum}: cost {12 * cost.mean():.4f} fixed {F:.4f} impact {k * np.sqrt(aum):.4f} net active {FG - 12 * cost.mean():.4f} capacity {cap:.1f}")

print("== Master: capacity")
def cap_parts(trades_rows, liq, G, **kw):
    by, t = ref.trade_costs(trades_rows, decision_of_row, liq, 1.0, **kw)
    F = 12 * by["fixed"].mean()
    k = 12 * by["impact_unit"].mean()
    cap = ((G - F) / k) ** 2 if G > F else 0.0
    return F, k, cap
F, k, cap = cap_parts(trades.loc[months], LIQ, G)
print(f"VR: G {G:.4f} F {F:.4f} k {k:.5f} capacity {cap:.2f}; net at 25 {G - F - k * 25 ** 0.5:.4f}, at 250 {G - F - k * 250 ** 0.5:.4f}; cost at 250 {F + k * 250 ** 0.5:.4f}")
Fs, ks, caps = cap_parts(trades.loc[months], LIQ, G, spread_mult=5.0, adv_mult=0.4)
print(f"VR stressed (spread x5, ADV x0.4): F {Fs:.4f} k {ks:.5f} capacity {caps:.2f}")
Ff, kf, capf = cap_parts(ftrades, LIQ, FG)
print(f"founder: G {FG:.4f} F {Ff:.4f} k {kf:.5f} capacity {capf:.2f}; net at 250 {FG - Ff - kf * 250 ** 0.5:.4f}")
print("VR months in trades", trades.loc[months].index.nunique(), "founder rows", ftrades.index.nunique())
