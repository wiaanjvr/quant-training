"""Every figure in C6.8's prose, questions and acceptance lines: the Farrington family (C032, GBP)."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from gen_c68 import BOND_RETURNS, positions  # noqa: E402

BASE = "GBP"
pos = positions()
fx = ref.usd_per_unit()
px = ref.prices()
br = pd.read_csv(BOND_RETURNS, parse_dates=["date"]).set_index("date")
b = ref.bonds().set_index("bond_id")
curves = ref.curves()
today = curves[curves["date"] == ref.AS_OF]

local, value, ccy = {}, {}, {}
for h, kind, c, q in pos[["holding", "kind", "currency", "quantity"]].itertuples(index=False):
    rate = fx.loc[ref.AS_OF, c] / fx.loc[ref.AS_OF, BASE]
    ccy[h] = c
    if kind == "share":
        local[h] = px[h].pct_change()
        value[h] = q * px.loc[ref.AS_OF, h] * rate
    else:
        r = b.loc[h]
        a = ref.bond_analytics(r.coupon_rate, r.coupons_per_year, r.maturity_date, r.clean_price, ref.AS_OF)
        local[h] = br[h]
        value[h] = q * a["dirty"] / 100 * rate
local = pd.DataFrame(local).dropna()
value = pd.Series(value)
w = value / value.sum()
print("window", local.index[0].date(), local.index[-1].date(), len(local))
print("value GBP", round(value.sum(), 2), "by ccy", w.groupby(pd.Series(ccy)).sum().round(4).to_dict())
S = fx[["USD", "ZAR"]].div(fx[BASE], axis=0)                        # GBP per unit
X = S.pct_change().loc[local.index]
y3 = curves[curves["tenor"] == "3M"].pivot(index="date", columns="currency", values="yield").loc[local.index]
base_ret = pd.DataFrame({h: (1 + local[h]) * (1 + (X[ccy[h]] if ccy[h] != BASE else 0)) - 1 for h in local})
hedged = pd.DataFrame({h: local[h] + ((y3[BASE] - y3[ccy[h]]) / 252 if ccy[h] != BASE else 0) for h in local})
rand_only = pd.DataFrame({h: hedged[h] if ccy[h] == "ZAR" else base_ret[h] for h in local})
port = {k: (v @ w).std() * math.sqrt(252) for k, v in (("unhedged", base_ret), ("hedged", hedged), ("rand hedged", rand_only))}
print("vol", {k: round(v, 5) for k, v in port.items()})
z95 = stats.norm.ppf(0.95)
for k, v in (("unhedged", base_ret), ("hedged", hedged), ("rand hedged", rand_only)):
    print(k, "1m 95% VaR", round(z95 * (v @ w).std() * math.sqrt(21), 5), "GBP", round(z95 * (v @ w).std() * math.sqrt(21) * value.sum(), 0))
# linear split
e = w.groupby(pd.Series(ccy)).sum().drop(BASE)
J = pd.concat([local, X[e.index].add_prefix("FX_")], axis=1)
x = pd.concat([w, e.add_prefix("FX_")])
C = J.cov() * 252
sig = math.sqrt(x @ C @ x)
comp = x * (C @ x) / sig
print("linear sigma", round(sig, 5), "currency share", round(comp.filter(like="FX_").sum() / sig, 4), comp.filter(like="FX_").round(5).to_dict())
print("asset share", round(comp.drop(comp.filter(like="FX_").index).sum() / sig, 4))
print("fx vols", (X.std() * math.sqrt(252)).round(4).to_dict(), "assets local vol", round((local @ w).std() * math.sqrt(252), 4))
# hedge carry on the last date
carry = {c: float(today[(today.currency == BASE) & (today.tenor == "3M")]["yield"].iloc[0] - today[(today.currency == c) & (today.tenor == "3M")]["yield"].iloc[0]) for c in ("USD", "ZAR")}
print("carry per unit hedged", carry, "family cost rand", round(e["ZAR"] * carry["ZAR"], 5), "both", round(e["ZAR"] * carry["ZAR"] + e["USD"] * carry["USD"], 5))
# bonds
zar_gbp = fx.loc[ref.AS_OF, "ZAR"] / fx.loc[ref.AS_OF, BASE]
print("ZAR per GBP", round(1 / zar_gbp, 4))
tot = {"dv01": 0, "exact": 0, "approx": 0, "el": 0, "selloff_unhedged": 0, "selloff_hedged": 0}
for h in ("VHB061", "VHB062"):
    r = b.loc[h]
    a = ref.bond_analytics(r.coupon_rate, r.coupons_per_year, r.maturity_date, r.clean_price, ref.AS_OF)
    face = pos.set_index("holding").loc[h, "quantity"]
    dirty_zar = face * a["dirty"] / 100
    g = ref.par_yield(today, "ZAR", a["maturity"])
    s = a["ytm"] - g
    dv01 = a["duration"] * dirty_zar * 1e-4 * zar_gbp
    up = ref.dirty_at(a["ytm"] + 0.01, a["t"], a["cf"], r.coupons_per_year)
    exact = (up - a["dirty"]) / a["dirty"] * dirty_zar * zar_gbp
    approx = (-a["duration"] * 0.01 + 0.5 * a["convexity"] * 1e-4) * dirty_zar * zar_gbp
    lin = -a["duration"] * 0.01 * dirty_zar * zar_gbp
    el = ref.RATING_PD[r.rating] * (dirty_zar - 0.40 * face) * zar_gbp
    shock = ref.dirty_at(a["ytm"] + 0.05, a["t"], a["cf"], r.coupons_per_year) / a["dirty"] - 1
    sell_u = dirty_zar * zar_gbp * ((1 + shock) * 0.85 - 1)
    sell_h = dirty_zar * zar_gbp * shock
    print(h, r.rating, "ytm", round(a["ytm"], 5), "T", round(a["maturity"], 3), "gov", round(g, 5), "spread bp", round(s * 1e4, 1),
          "D", round(a["duration"], 3), "C", round(a["convexity"], 2), "value GBP", round(dirty_zar * zar_gbp, 0), "DV01 GBP", round(dv01, 2),
          "+100bp exact", round(exact, 0), "approx", round(approx, 0), "linear", round(lin, 0), "EL GBP", round(el, 0),
          "implied PD", round(s / 0.6, 4), "selloff u/h", round(sell_u, 0), round(sell_h, 0), "local shock", round(shock, 4))
    for k, v in (("dv01", dv01), ("exact", exact), ("approx", approx), ("el", el), ("selloff_unhedged", sell_u), ("selloff_hedged", sell_h)):
        tot[k] += v
print("totals", {k: round(v, 2) for k, v in tot.items()})
print("bond value share", round(w[["VHB061", "VHB062"]].sum(), 4), "value", round(value[["VHB061", "VHB062"]].sum(), 0))
# duration alone and the convexity terms at 100 and 300 bps (explore e3)
lin3 = sum(-ref.bond_analytics(b.loc[h].coupon_rate, 2, b.loc[h].maturity_date, b.loc[h].clean_price, ref.AS_OF)["duration"] * s_ * value[h]
           for h in ("VHB061", "VHB062") for s_ in (0.03,))
conv = {s_: sum(0.5 * ref.bond_analytics(b.loc[h].coupon_rate, 2, b.loc[h].maturity_date, b.loc[h].clean_price, ref.AS_OF)["convexity"] * s_ ** 2 * value[h]
                for h in ("VHB061", "VHB062")) for s_ in (0.01, 0.03)}
print("duration-only +300bp", round(lin3), "convexity terms", {k: round(v) for k, v in conv.items()})
