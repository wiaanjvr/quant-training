"""Every figure in C7.6's prose, questions, dialogue and debriefs (run from the repository root, sandbox python)."""
import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("c7b_ref", HERE / "ref.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)

S, SHARES = 38.07, 1_500_000
T = ref.year_fraction("2026-08-10", "2028-08-10")
r = ref.zero_rate("EUR", "2026-08-10", T)
print("T", T, "r", round(r, 6), "value", S * SHARES)
print("floor 32", 32 * SHARES, 32 / S, "cap 48", 48 * SHARES, 48 / S)
print("HLD 1y vol to 10 Aug", round(ref.hist_vol(ref.closes("HLD"), "2026-08-10"), 4))
c = ref.closes("HLD")
print("HLD fall from Dec 2023 high?", c.max(), c.idxmax(), c.min(), c.idxmin())
print("parity put from call 13.50 K 32:", round(13.50 - S + 32 * math.exp(-r * T), 4))
spot = np.array([20.0, 40.0, 60.0])
print("q1", (spot + np.maximum(32 - spot, 0) - np.maximum(spot - 48, 0)).tolist())
print("covered call max profit", 48 - S + 7.37, "protective put breakeven", S + 6.68, "put cost share of price", 6.68 / S)
bank = pd.read_csv("content/lessons/C7/C7.6/master/files/bank_quotes.csv")
F = bank.strike + (bank.call - bank.put) * math.exp(r * T)
print("implied forwards", F.round(4).tolist())
good = F[bank.strike != 44.0]
print("sheet forward mean", good.mean(), "median", F.median(), "carry", S * math.exp(r * T))
print("borrow", r - math.log(good.mean() / S) / T)
p32 = bank.set_index("strike").loc[32.0, "put"]
c50, c52 = bank.set_index("strike").loc[50.0, "call"], bank.set_index("strike").loc[52.0, "call"]
kz = 50 + 2 * (c50 - p32) / (c50 - c52)
print("zero-cost cap", kz, "shortfall", kz - 48, "collar net at bank legs", 6.68 - 7.37, (6.68 - 7.37) * SHARES)
ts = pd.read_csv("content/lessons/C7/C7.6/apply/files/term_sheet.csv")
for name, g in ts.groupby("structure", sort=False):
    net = float((g.quantity * g.premium).sum())
    xs = np.concatenate([[0.0], g.strike.to_numpy(), [1e6]])
    vals = []
    for x in xs:
        v = x + sum(q * (max(x - k, 0) if kind == "call" else max(k - x, 0)) for kind, k, q in zip(g.kind, g.strike, g.quantity)) - net
        vals.append(v * SHARES)
    slope_inf = 1 + sum(q for kind, q in zip(g.kind, g.quantity) if kind == "call")
    print(f"{name:15} net {net:+.2f} ({net * SHARES:,.0f}) floor {min(vals[:-1]):,.0f} cap {'inf' if slope_inf > 0 else f'{max(vals[:-1]):,.0f}'}")
