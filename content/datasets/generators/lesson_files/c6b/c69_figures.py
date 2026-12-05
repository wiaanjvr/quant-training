"""Every figure in C6.9's prose, questions and acceptance lines: the Iyer Family Trust (C025, USD)."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from gen_c69 import book, positions  # noqa: E402

pos = positions()
values, risk, beta = book(pos)
V = values.sum()
kind = pos.set_index("holding")["kind"]
ccy = pos.set_index("holding")["currency"]
fx = ref.usd_per_unit()
print("value", round(V, 2), "by kind", (values.groupby(kind).sum() / V).round(4).to_dict(), "GBP", round(values[ccy == "GBP"].sum() / V, 4))
shares = kind[kind == "share"].index
s_eq = float((values[shares] * beta[shares]).sum())
dv01 = {h: r["duration"] * values[h] * 1e-4 for h, r in risk.items()}
print("equity sens per 1%", round(s_eq * 0.01, 0), "portfolio beta", round(s_eq / V, 4), "share beta avg", round(s_eq / values[shares].sum(), 4))
print("DV01", {h: round(v, 1) for h, v in dv01.items()}, "total", round(sum(dv01.values()), 1))
print("bond detail", {h: (r["rating"], round(r["ytm"], 4), round(r["duration"], 2), round(r["maturity"], 2)) for h, r in risk.items()})
v_gbp = values[ccy == "GBP"].sum()
print("GBP per 1%", round(v_gbp * 0.01, 0), "gold per 1%", round(values["KGLD"] * 0.01, 0))


def reprice(h, dy):
    r = risk[h]
    return values[h] * (ref.dirty_at(r["ytm"] + dy, r["t"], r["cf"], 2) / r["dirty"] - 1)


# historical library
results = {}
for env, (a, b) in ref.LIBRARY.items():
    e = ref.environment(env).pivot(index="date", columns="ticker", values="close")
    move = e.loc[b] / e.loc[a] - 1
    gbp_move = fx.loc[b, "GBP"] / fx.loc[a, "GBP"] - 1
    pnl_sh = sum(values[h] * ((1 + move[h]) * (1 + (gbp_move if ccy[h] == "GBP" else 0)) - 1) for h in shares)
    pnl_b = 0.0
    if env == "rate_shock":
        m = ref.environment_market("rate_shock")
        d2 = m.loc[b, "yield_usd_2y"] - m.loc[a, "yield_usd_2y"]
        d10 = m.loc[b, "yield_usd_10y"] - m.loc[a, "yield_usd_10y"]
        pnl_b = sum(reprice(h, ref.rate_shock_dy(r["maturity"], d2, d10)) for h, r in risk.items())
        print("rate shock dy2", round(d2, 5), "dy10", round(d10, 5), {h: round(ref.rate_shock_dy(r["maturity"], d2, d10), 5) for h, r in risk.items()})
    idx = ref.environment_market(env)["index"]
    results[env] = (pnl_sh + pnl_b) / V
    print(env, a, b, "index", round(idx.loc[b] / idx.loc[a] - 1, 4), "GBP", round(gbp_move, 4), "shares", round(pnl_sh, 0), "bonds", round(pnl_b, 0),
          "total", round(pnl_sh + pnl_b, 0), "frac", round((pnl_sh + pnl_b) / V, 4), "shares-only frac of shares", round(pnl_sh / values[shares].sum(), 4))


# hypothetical scenarios
def hypothetical(eq, dy, spread, gbp, gold):
    sh = sum(values[h] * ((1 + beta[h] * eq) * (1 + (gbp if ccy[h] == "GBP" else 0)) - 1) for h in shares)
    bd = sum(reprice(h, dy + spread.get(r["rating"], 0.0)) for h, r in risk.items())
    gd = values["KGLD"] * gold
    lin = s_eq * eq + v_gbp * gbp + values["KGLD"] * gold - sum(dv01[h] * 1e4 * (dy + spread.get(r["rating"], 0.0)) for h, r in risk.items())
    return sh, bd, gd, sh + bd + gd, lin


for name, args in (("crash", (-0.35, -0.01, {"BBB": 0.025, "B": 0.06}, -0.15, 0.15)),
                   ("inflation", (-0.15, 0.02, {"BBB": 0.01, "B": 0.025}, 0.0, -0.05))):
    sh, bd, gd, tot, lin = hypothetical(*args)
    print(name, "shares", round(sh, 0), "bonds", round(bd, 0), "gold", round(gd, 0), "total", round(tot, 0), "frac", round(tot / V, 4), "linear", round(lin, 0))

# reverse stress
eq = ref.index_returns()
c = ref.curves()
r10 = c[(c.currency == "USD") & (c.tenor == "10Y")].set_index("date")["yield"].diff()
gb = fx["GBP"].pct_change()
au = ref.gold().pct_change()
F = pd.DataFrame({"equity": eq, "rates": r10, "sterling": gb, "gold": au}).dropna()
s = np.array([s_eq, -sum(dv01.values()) * 1e4, v_gbp, values["KGLD"]])
print("factor days", len(F), "corr\n", F.corr().round(3), "\nvols annual", (F.std() * math.sqrt(252)).round(4).to_dict())
L = V / 3
h = 63
x, k, p = ref.reverse_stress(s, F.cov().to_numpy() * h, L)
print("s", s.round(0), "x*", dict(zip(F.columns, x.round(4))), "k", round(k, 3), "p", p)
reg = pd.read_csv(ref.V1 / "market" / "regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
st = F[reg.reindex(F.index).isin(["bear", "high_volatility"])]
xs, ks, ps = ref.reverse_stress(s, st.cov().to_numpy() * h, L)
print("stress days", len(st), "x*", dict(zip(F.columns, xs.round(4))), "k", round(ks, 3), "p", ps, "\nstress corr\n", st.corr().round(3))
# crisis correlation set by hand
sd = F.std().to_numpy()
C = F.corr().to_numpy().copy()
crisis = {("equity", "rates"): 0.6, ("equity", "sterling"): 0.7, ("equity", "gold"): -0.6, ("rates", "gold"): 0.5, ("sterling", "gold"): 0.4, ("rates", "sterling"): -0.3}
names = list(F.columns)
for (a_, b_), v in crisis.items():
    i, j = names.index(a_), names.index(b_)
    C[i, j] = C[j, i] = v
print("hand eig", np.linalg.eigvalsh(C).round(4))
Cr = ref.repair(C)
print("repaired\n", pd.DataFrame(Cr, index=names, columns=names).round(4), "eig", np.linalg.eigvalsh(Cr).round(6))
xc, kc, pc = ref.reverse_stress(s, Cr * np.outer(sd, sd) * h, L)
print("crisis x*", dict(zip(names, xc.round(4))), "k", round(kc, 3), "p", pc)
# full revaluation at x*
full = (sum(values[hh] * ((1 + beta[hh] * x[0]) * (1 + (x[2] if ccy[hh] == "GBP" else 0)) - 1) for hh in shares)
        + sum(reprice(hh, x[1]) for hh in risk) + values["KGLD"] * x[3])
print("full revaluation at x*", round(full, 0), "target", round(-L, 0))
# the Master: worst 63- and 252-day windows of the shares (bonds and gold held), and the committee's crisis matrix
for env_name in ref.LIBRARY:
    e = ref.environment(env_name).pivot(index="date", columns="ticker", values="close")
    P = e[list(shares)].to_numpy()
    X = np.column_stack([(fx[ccy[h]] / fx["USD"]).reindex(pd.to_datetime(e.index)).to_numpy() for h in shares])
    for d in (63, 252):
        pnl = ((P[d:] / P[:-d]) * (X[d:] / X[:-d]) - 1) @ values[list(shares)].to_numpy()
        i = int(np.argmin(pnl))
        print(env_name, d, e.index[i], e.index[i + d], round(pnl[i] / V, 4))
C2 = F.corr().to_numpy().copy()
for (a_, b_), v in {("equity", "rates"): -0.5, ("equity", "sterling"): 0.8, ("rates", "sterling"): 0.5}.items():
    i, j = names.index(a_), names.index(b_)
    C2[i, j] = C2[j, i] = v
print("committee eigenvalues", np.linalg.eigvalsh(C2).round(4))
xk, kk, _ = ref.reverse_stress(s, ref.repair(C2) * np.outer(sd, sd) * 63, L)
print("committee crisis x*", dict(zip(names, xk.round(4))), "k", round(kk, 3))
