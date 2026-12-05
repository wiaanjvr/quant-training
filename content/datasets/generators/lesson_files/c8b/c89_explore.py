import numpy as np
import pandas as pd

import c8bref as ref

d, fx = ref.dual_listing()
disc = ref.parity_discount(d["HOPL"], d["HONV"], fx["GBP"], fx["EUR"])
t, g = ref.df_test(disc.to_numpy())
phi = 1 + g
print("discount mean", disc.mean(), "sd", disc.std(), "DF t", t, "phi", phi, "half-life", np.log(0.5) / np.log(phi))
# Engle-Granger with estimated slope on log USD prices
lp = np.log(d["HOPL"] * fx["GBP"].reindex(d.index)); ln = np.log(d["HONV"] * fx["EUR"].reindex(d.index))
X = np.column_stack([np.ones(len(ln)), ln]); b = np.linalg.lstsq(X, lp, rcond=None)[0]
u = lp - X @ b
print("EG slope", b[1], "EG t", ref.df_test(u.to_numpy(), constant=False)[0])
print("DF t of each log price", ref.df_test(lp.to_numpy())[0], ref.df_test(ln.to_numpy())[0])
# without FX: local currencies
lpl = np.log(2 * d["HOPL"]); lnl = np.log(d["HONV"])
print("discount in local currencies (wrong) sd", (lpl - lnl).std(), "DF t", ref.df_test((lpl - lnl).to_numpy())[0])
pos = ref.spread_positions(disc)
z = ref.zscore_rolling(disc, 126)
chg = pos.diff().fillna(pos.iloc[0])
print("entries", ((pos != 0) & (pos.shift(1).fillna(0) == 0)).sum(), "days in", (pos != 0).sum(), "of", len(pos))
# trade log
trades = []; cur = None
for day, p in pos.items():
    prev = cur["side"] if cur else 0
    if cur is None and p != 0:
        cur = {"entry": day, "side": p, "d0": disc[day], "worst": disc[day]}
    elif cur is not None:
        cur["worst"] = min(cur["worst"], disc[day]) if cur["side"] == 1 else max(cur["worst"], disc[day])
        if p == 0:
            cur.update(exit=day, d1=disc[day], z=z[day]); trades.append(cur); cur = None
for tr in trades:
    print(tr["entry"].date(), tr["exit"].date(), tr["side"], round(tr["d0"], 4), round(tr["d1"], 4), "worst", round(tr["worst"], 4), "pnl", round(tr["side"] * (tr["d1"] - tr["d0"]), 4), "z exit", round(tr["z"], 2))
if cur: print("open", cur)
