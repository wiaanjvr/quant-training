"""Every figure in C7.8's prose, questions, dialogue and debriefs (run from the repository root, sandbox python)."""
import importlib.util
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("c7b_ref", HERE / "ref.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)

SH = 1_500_000
EXP = "2028-08-10"
c = ref.closes("HLD")
state = {}
for day in ("2026-08-10", "2026-10-30"):
    S = float(c[day])
    T = ref.year_fraction(day, EXP)
    r = ref.zero_rate("EUR", day, T)
    v = ref.hist_vol(c, day)
    P, C = ref.bs("put", S, 32, T, r, v), ref.bs("call", S, 50, T, r, v)
    gp, gc = ref.greeks("put", S, 32, T, r, v), ref.greeks("call", S, 50, T, r, v)
    pos = {k: (1.0 if k == "delta" else 0.0) + gp[k] - gc[k] for k in gp}
    state[day] = dict(S=S, T=T, r=r, v=v, P=P, C=C, gp=gp, gc=gc, pos=pos, value=S + P - C)
    print(day, f"S {S} T {T:.6f} r {r:.6f} v {v:.6f} put {P:.4f} call {C:.4f} value/share {S + P - C:.4f}")
    print("   put greeks", {k: round(x, 5) for k, x in gp.items()})
    print("   call greeks", {k: round(x, 5) for k, x in gc.items()})
    print("   position per share", {k: round(x, 5) for k, x in pos.items()}, "position EUR delta", round(pos["delta"] * SH))

a, b = state["2026-08-10"], state["2026-10-30"]
dS, dv, dr, dt = b["S"] - a["S"], b["v"] - a["v"], b["r"] - a["r"], a["T"] - b["T"]
actual = b["value"] - a["value"]
terms = {"delta": a["pos"]["delta"] * dS, "gamma": 0.5 * a["pos"]["gamma"] * dS ** 2, "vega": a["pos"]["vega"] * dv,
         "theta": a["pos"]["theta"] * dt, "rho": a["pos"]["rho"] * dr}
print("share gain/share", dS, "EUR", dS * SH, "pct", dS / a["S"])
print("position gain/share", actual, "EUR", actual * SH, "pct of start value", actual / a["value"])
for k, x in terms.items():
    print(f"  {k:6} {x:+.4f} per share  EUR {x * SH:+,.0f}")
print("  residual", actual - sum(terms.values()), "EUR", (actual - sum(terms.values())) * SH)
print("options change EUR", ((b["P"] - b["C"]) - (a["P"] - a["C"])) * SH)
print("dt", dt, "dv", dv, "dr", dr)

# step-size study for the call's gamma at 30 Oct (central second difference, relative bump h * S)
S, T, r, v = b["S"], b["T"], b["r"], b["v"]
exact = ref.greeks("call", S, 50, T, r, v)
for h in (1e-1, 1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7):
    dS_ = h * S
    up, mid, dn = ref.bs("call", S + dS_, 50, T, r, v), ref.bs("call", S, 50, T, r, v), ref.bs("call", S - dS_, 50, T, r, v)
    g = (up - 2 * mid + dn) / dS_ ** 2
    dl = (up - dn) / (2 * dS_)
    print(f"h {h:.0e}: delta rel err {abs(dl / exact['delta'] - 1):.1e}  gamma rel err {abs(g / exact['gamma'] - 1):.1e}")
# vega by bump
for hv in (1e-2, 1e-4, 1e-6):
    vg = (ref.bs("call", S, 50, T, r, v + hv) - ref.bs("call", S, 50, T, r, v - hv)) / (2 * hv)
    print("vega bump", hv, "rel err", abs(vg / exact["vega"] - 1))
# questions
print("q-delta of collar per share at 10 Aug", a["pos"]["delta"])
print("theta per day of position EUR", a["pos"]["theta"] / 365 * SH, "vega per vol point EUR", a["pos"]["vega"] * 0.01 * SH)
print("call 50 delta 30 Oct", b["gc"]["delta"], "put", b["gp"]["delta"])

# the crash of 30 October (explore e2, master FINDINGS): position per share, vol 0.4549, T = 650/365, r = 0.025388
S2, T2, r2, v2 = 46.14, 650 / 365, 0.025388, 0.4549
P = lambda s: s + ref.bs("put", s, 32, T2, r2, v2) - ref.bs("call", s, 50, T2, r2, v2)  # noqa: E731
gp, gc = ref.greeks("put", S2, 32, T2, r2, v2), ref.greeks("call", S2, 50, T2, r2, v2)
d, g = 1 + gp["delta"] - gc["delta"], gp["gamma"] - gc["gamma"]
dS = -0.3 * S2
print("crash full", P(0.7 * S2) - P(S2), "delta", d * dS, "delta-gamma", d * dS + 0.5 * g * dS * dS, "EUR", SH * (P(0.7 * S2) - P(S2)))
print("vega per point EUR", (gp["vega"] - gc["vega"]) * 0.01 * SH, "shares alone", SH * 0.3 * S2)
