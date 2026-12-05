"""Reference figures for C7.B1, the concentrated founder (run from the repository root, sandbox python)."""
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("c7b_ref", HERE / "ref.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)
c7a = ref.c7a

D = "2026-10-30"
FILES = Path("content/lessons/C7/C7.B1/part1/files")
fam = json.loads((FILES / "penrose.json").read_text())
S, Q, SH = 46.14, 0.01, 1_500_000
X = ref.gbp_per_eur(D)
print("GBP per EUR", X)


def smile(sheet, T, r):
    ks = sheet.strike.to_numpy(float)
    vs = np.array([ref.implied_vol(p, k, S, K, T, r, Q) for p, k, K in zip(sheet.price, sheet.kind, sheet.strike)])
    return ks, vs


out = {}
T28, T27 = ref.year_fraction(D, "2028-08-10"), ref.year_fraction(D, "2027-10-29")
r28, r27 = ref.zero_rate("EUR", D, T28), ref.zero_rate("EUR", D, T27)
k28, v28 = smile(pd.read_csv(FILES / "hld_quotes_2028.csv"), T28, r28)
k27, v27 = smile(pd.read_csv(FILES / "hld_quotes_2027.csv"), T27, r27)
vp, vc = float(np.interp(32, k28, v28)), float(np.interp(50, k28, v28))
V = lambda s: s + ref.bs("put", s, 32, T28, r28, vp, Q) - ref.bs("call", s, 50, T28, r28, vc, Q)  # noqa: E731
out["put_vol"], out["call_vol"] = vp, vc
out["position_value_gbp"] = SH * V(S) * X
out["position_delta"] = SH * (1 + ref.greeks("put", S, 32, T28, r28, vp, Q)["delta"] - ref.greeks("call", S, 50, T28, r28, vc, Q)["delta"])
for m, key in ((-0.3, "stress_minus_30_gbp"), (-0.5, "stress_minus_50_gbp"), (0.3, "stress_plus_30_gbp")):
    out[key] = SH * (V(S * (1 + m)) - V(S)) * X
vn = float(np.interp(41.5, k27, v27))
out["new_put_vol"] = vn
out["new_put_cost_eur"] = SH * ref.bs("put", S, 41.5, T27, r27, vn, Q)
out["new_put_cost_pct"] = out["new_put_cost_eur"] / (SH * S) / T27
P2 = lambda s: ref.bs("put", s, 41.5, T27, r27, vn, Q)  # noqa: E731
out["stress_minus_30_with_new_put_gbp"] = (SH * (V(S * 0.7) - V(S)) + SH * (P2(S * 0.7) - P2(S))) * X
print("r28 r27", r28, r27, "T", T28, T27)

# ---- part 2: ladder and liabilities on the GBP curve
qg = c7a.curve_quotes("GBP", D)
bonds = pd.read_csv(f"{ref.ROOT}/finance/bonds.csv").set_index("bond_id")


def curve(q):
    return c7a.bootstrap(q, "GBP")


def liab_value(q):
    ts, dfs = curve(q)
    return sum(x["amount"] * float(c7a.discount(ts, dfs, (pd.Timestamp(x["date"]) - pd.Timestamp(D)).days / 365)) for x in fam["liabilities"])


spreads = {}
base_ts, base_dfs = curve(qg)
for h in fam["ladder"]:
    b = bonds.loc[h["bond_id"]]
    t, cf, w, acc = c7a.bond_flows(b.coupon_rate, int(b.coupons_per_year), b.maturity_date, D)
    dirty = b.clean_price + acc
    disc = cf * c7a.discount(base_ts, base_dfs, t)
    spreads[h["bond_id"]] = (t, cf, brentq(lambda s: float((disc * np.exp(-s * t)).sum()) - dirty, -0.5, 2.0, xtol=1e-15), dirty)


def ladder_value(q, extra=None):
    ts, dfs = curve(q)
    total = 0.0
    for h in (extra or fam["ladder"]):
        t, cf, s, _ = spreads[h["bond_id"]] if h["bond_id"] in spreads else spread_of(h["bond_id"])
        total += h["face"] / 100 * float((cf * c7a.discount(ts, dfs, t) * np.exp(-s * t)).sum())
    return total


def spread_of(bond_id):
    b = bonds.loc[bond_id]
    t, cf, w, acc = c7a.bond_flows(b.coupon_rate, int(b.coupons_per_year), b.maturity_date, D)
    dirty = b.clean_price + acc
    disc = cf * c7a.discount(base_ts, base_dfs, t)
    return t, cf, brentq(lambda s: float((disc * np.exp(-s * t)).sum()) - dirty, -0.5, 2.0, xtol=1e-15), dirty


def shifted(q, d):
    return {k: v + d.get(k, 0.0) for k, v in q.items()}


allbp = lambda x: {k: x for k in qg}  # noqa: E731
out["liabilities_value"] = liab_value(qg)
out["ladder_value"] = ladder_value(qg)
out["market_value_check"] = sum(h["face"] / 100 * spreads[h["bond_id"]][3] for h in fam["ladder"])
out["surplus"] = out["ladder_value"] - out["liabilities_value"]
out["dv01_ladder"] = -(ladder_value(shifted(qg, allbp(1e-4))) - ladder_value(shifted(qg, allbp(-1e-4)))) / 2
out["dv01_liabilities"] = -(liab_value(shifted(qg, allbp(1e-4))) - liab_value(shifted(qg, allbp(-1e-4)))) / 2
one = [{"bond_id": "VHB019", "face": 100}]
dv01_019 = -(ladder_value(shifted(qg, allbp(1e-4)), one) - ladder_value(shifted(qg, allbp(-1e-4)), one)) / 2
out["hedge_face_2033"] = -100 * (out["dv01_ladder"] - out["dv01_liabilities"]) / dv01_019
for d, key in ((allbp(0.01), "parallel_up_surplus_change"), (allbp(-0.01), "parallel_down_surplus_change"),
               ({"3M": -0.005, "6M": -0.005, "1Y": -0.005, "2Y": -0.005, "5Y": 0.0, "10Y": 0.005, "30Y": 0.0075}, "steepener_surplus_change")):
    q2 = shifted(qg, d)
    out[key] = (ladder_value(q2) - liab_value(q2)) - out["surplus"]
for bid in ("VHB023", "VHB024"):
    t, cf, s, _ = spreads[bid]
    out[f"pd_{bid}"] = 1 - math.exp(-s / 0.6 * t[-1])
out["fairlight_pd_2031"] = out["pd_VHB024"]
out["credit_expected_loss"] = sum(h["face"] * 0.6 * out[f"pd_{h['bond_id']}"] for h in fam["ladder"] if h["bond_id"] in ("VHB023", "VHB024"))
print("spreads", {k: round(v[2], 6) for k, v in spreads.items()}, "dv01 VHB019 per 100", dv01_019)

# ---- part 3: euro income
qe = c7a.curve_quotes("EUR", D)
ets, edfs = c7a.bootstrap(qe, "EUR")
fwds = []
for x in fam["euro_income"]:
    t = (pd.Timestamp(x["date"]) - pd.Timestamp(D)).days / 365
    fwds.append(X * float(c7a.discount(ets, edfs, t)) / float(c7a.discount(base_ts, base_dfs, t)))
out["eur_gbp_spot"] = X
out["income_locked_gbp"] = sum(f * x["amount"] for f, x in zip(fwds, fam["euro_income"]))
out["income_at_spot_gbp"] = X * sum(x["amount"] for x in fam["euro_income"])
out["hedge_carry_gbp"] = out["income_locked_gbp"] - out["income_at_spot_gbp"]
out["fx_stress_income_unhedged_gbp"] = -0.1 * out["income_at_spot_gbp"]
out["fx_stress_shares_gbp"] = -0.1 * out["position_value_gbp"]
print("forwards", [round(f, 6) for f in fwds])
for k, v in out.items():
    print(f"{k:36} {v:,.6f}")
