"""Every figure in C7.9's prose, questions, dialogue and debriefs (run from the repository root, sandbox python)."""
import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("c7b_ref", HERE / "ref.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)

lv = ref.index_levels()
out = {}
for day, expiry, f in (("2025-10-30", "2026-10-30", "index_quotes_2025.csv"), ("2026-10-30", "2027-10-29", "index_quotes_2026.csv")):
    S, T = float(lv[day]), ref.year_fraction(day, expiry)
    r = ref.zero_rate("USD", day, T)
    q = pd.read_csv(f"content/lessons/C7/C7.9/apply/files/{f}")
    q["vol"] = [ref.implied_vol(p, k, S, K, T, r) for p, k, K in zip(q.price, q.kind, q.strike)]
    q["pct"] = (q.strike / S).round(3)
    out[day] = (S, T, r, q)
    print(day, "S", S, "T", round(T, 6), "r", round(r, 6), "realised", round(ref.hist_vol(lv, day), 4))
    print(q.round(4).to_string())
    k90 = round(0.9 * S)
    k110 = round(1.1 * S)
    print("90% put price/S", q.loc[q.strike == k90, "price"].iloc[0] / S, "vol90", q.loc[q.strike == k90, "vol"].iloc[0],
          "vol110", q.loc[q.strike == k110, "vol"].iloc[0])
S, T, r, q = out["2026-10-30"]
print("vega of 90% put today", ref.greeks("put", S, round(0.9 * S), T, r, q.loc[q.strike == round(0.9 * S), "vol"].iloc[0])["vega"])
# last year's vol applied today
S1, T1, r1, q1 = out["2025-10-30"]
v_last = q1.loc[q1.strike == round(0.9 * S1), "vol"].iloc[0]
print("today's 90% put at last year's 90% vol", ref.bs("put", S, round(0.9 * S), T, r, v_last) / S)
# Newton from 0.2 on the 90% put today
price = q.loc[q.strike == round(0.9 * S), "price"].iloc[0]
v = 0.2
for i in range(5):
    p = ref.bs("put", S, round(0.9 * S), T, r, v)
    vg = ref.greeks("put", S, round(0.9 * S), T, r, v)["vega"]
    v -= (p - price) / vg
    print("newton", i + 1, v)
print("bounds 90% put", ref.bounds("put", S, round(0.9 * S), T, r))
print("bounds 120% call", ref.bounds("call", S, round(1.2 * S), T, r))
# deep OTM put vega and sensitivity of vol to a 1 cent error
k70 = round(0.7 * S)
v70 = q.loc[q.strike == k70, "vol"].iloc[0]
print("70% put vega", ref.greeks("put", S, k70, T, r, v70)["vega"], "1 cent in price moves vol by", 0.01 / ref.greeks("put", S, k70, T, r, v70)["vega"])
# the master: interpolation at 85% (linear in strike among valid quotes)
K85 = 0.85 * S
print("K85", K85)
print("Newton inputs at 20%:", ref.bs("put", S, 1026, T, r, 0.2), ref.greeks("put", S, 1026, T, r, 0.2)["vega"])
q26 = out["2026-10-30"][3].set_index("strike")["vol"]
print("C7.9 master: vol at 1,000 =", np.interp(1000, [969, 1026], [q26[969.0], q26[1026.0]]))
