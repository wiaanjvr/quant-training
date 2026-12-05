"""Every figure in the C7.6 to C7.10 review drills, and the data claims behind them (sandbox python, repository root)."""
import importlib.util
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("c7b_ref", HERE / "ref.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)
c7a = ref.c7a
D = "2026-10-30"

# c7_6_index_put_from_call
print("put from call", 82.40 - 1139.57 + 1100 * math.exp(-0.03361 * 0.5), "USD 6M zero", ref.zero_rate("USD", D, 0.5))
# c7_6_covered_call_income
print("covered call cap", 145 - 132.57 + 9.10, "at 100", 100 - 132.57 + 9.10, "regret", 145 + 9.10)
# c7_7_trust_options
r15 = ref.zero_rate("USD", D, 1.5)
print("USD 18M zero", r15, "QLN close", float(ref.closes("QLN")[D]), "QLN vol", ref.hist_vol(ref.closes("QLN"), D))
for v in (0.30, 0.25):
    print("trust call at", v, ref.bs("call", 114.59, 100, 1.5, 0.0347, v), "x 40,000", 40_000 * ref.bs("call", 114.59, 100, 1.5, 0.0347, v))
# c7_7_paths_needed
print("paths", 20_000 * (0.31 / 0.05) ** 2, "band", 97.42 - 1.96 * 0.31, 97.42 + 1.96 * 0.31)
# c7_8
print("delta after 2%", 0.62 + 0.0011 * 0.02 * 1139.57, "units", 250 * 10 * 0.62, "re-long", (0.0011 * 0.02 * 1139.57) * 2500)
print("desk", 182_400 / 100, -61_320 / 365, -95_000 / 1e4, "move", 182_400 * 0.02 - 61_320 * 3 / 365 - 95_000 * 0.001)
# c7_9_broker_put_vol
print("JNF realised", ref.hist_vol(ref.closes("JNF"), D), "close", float(ref.closes("JNF")[D]), "USD 1Y zero", ref.zero_rate("USD", D, 1.0))
print("broker put vol", ref.implied_vol(6.10, "put", 132.57, 120.0, 1.0, 0.033953))
print("skew note", 100 * (0.241 - 0.178))
# c7_10_gilt_dv01_hedge: the 2031 gilt's DV01 per 100 (VHB018), C7.2's measure
tab = c7a.bond_table().set_index("bond_id")
row = tab.loc["VHB018"]
print("VHB018 dv01 per 100", row["mod"] * row.dirty * 1e-4)
dv = round(row["mod"] * row.dirty * 1e-4, 4)
print("face", 100 * 3420 / dv, "residual at 7m", 3420 - 70_000 * dv)
# c7_10_protection_budget
print("LDR close", float(ref.closes("LDR")[D]), "annual", 2.95 / 66.87 / 0.5, "breakeven", 1 - (60 - 2.95) / 66.87)
