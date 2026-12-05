"""Figures in C7.P1's acceptance, understanding and debrief (sandbox python, repository root)."""
import importlib.util
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("c7b_ref", HERE / "ref.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)
c7a = ref.c7a
D = "2026-10-30"

# part 1: the 2034 Treasury off the USD curve, no spread
ts, dfs = c7a.curve_for("USD", D)
t, cf, w, acc = c7a.bond_flows(0.03875, 2, "2034-04-15", D)
pv = cf * c7a.discount(ts, dfs, t)
print("2034 Treasury off the curve", pv.sum(), "duration", (t * pv).sum() / pv.sum())
# part 2 and 3: Isobel's position on the EUR curve, crash -30% and vol +0.15
T = ref.year_fraction(D, "2028-08-10")
r = ref.zero_rate("EUR", D, T)
V = lambda s, v: s + ref.bs("put", s, 32, T, r, v) - ref.bs("call", s, 50, T, r, v)  # noqa: E731
print("EUR rate to 10 Aug 2028", r, "position", 1.5e6 * V(46.14, 0.4549), "crash", 1.5e6 * (V(0.7 * 46.14, 0.6049) - V(46.14, 0.4549)),
      "shares", -1.5e6 * 0.3 * 46.14)


# the Okafors' hedged Treasuries off the USD curve, parallel +1 point and the designed steepener
def value(quotes):
    ts_, dfs_ = c7a.bootstrap(quotes, "USD")
    total = 0.0
    for coupon, maturity, face in ((0.03875, "2034-04-15", 8e6), (0.03625, "2029-04-15", -21.95e6)):
        tt, cc, _, _ = c7a.bond_flows(coupon, 2, maturity, D)
        total += face / 100 * float((cc * c7a.discount(ts_, dfs_, tt)).sum())
    return total


q = c7a.curve_quotes("USD", D)
steep = {"3M": -0.005, "6M": -0.005, "1Y": -0.005, "2Y": -0.005, "5Y": 0.0, "10Y": 0.005, "30Y": 0.0075}
base = value(q)
print("okafor", base, "parallel", value({k: v + 0.01 for k, v in q.items()}) - base,
      "steepener", value({k: v + steep[k] for k, v in q.items()}) - base)
