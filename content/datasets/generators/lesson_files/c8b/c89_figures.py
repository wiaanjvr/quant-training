"""Every figure C8.9 quotes."""
import numpy as np
import pandas as pd

import c8bref as ref

d, fx = ref.dual_listing()
disc = ref.parity_discount(d["HOPL"], d["HONV"], fx["GBP"], fx["EUR"])
t, g = ref.df_test(disc.to_numpy())
print("days", len(disc), "mean", round(disc.mean(), 4), "sd", round(disc.std(), 4), "min", round(disc.min(), 4), disc.idxmin().date(), "max", round(disc.max(), 4))
print("DF t", round(t, 3), "phi", round(1 + g, 4), "half-life", round(np.log(0.5) / np.log(1 + g), 2))
lp = np.log(d["HOPL"] * fx["GBP"].reindex(d.index)); ln = np.log(d["HONV"] * fx["EUR"].reindex(d.index))
X = np.column_stack([np.ones(len(ln)), ln]); b = np.linalg.lstsq(X, lp, rcond=None)[0]
print("EG slope", round(b[1], 4), "EG t", round(ref.df_test((lp - X @ b).to_numpy(), constant=False)[0], 3))
print("DF of log USD prices", round(ref.df_test(lp.to_numpy())[0], 2), round(ref.df_test(ln.to_numpy())[0], 2))
# before the episode
pre = disc[disc.index < "2025-10-13"]
tp, gp = ref.df_test(pre.to_numpy())
print("pre-episode mean", round(pre.mean(), 4), "DF t", round(tp, 3))
z = ref.zscore_rolling(disc, 126)
print("z min", round(z.min(), 3), z.idxmin().date())
pos = ref.spread_positions(disc)
usd = pd.DataFrame({"HOPL": d["HOPL"] * fx["GBP"].reindex(d.index), "HONV": d["HONV"] * fx["EUR"].reindex(d.index)})
r = usd.pct_change().iloc[1:]
w = pd.DataFrame({"HOPL": pos, "HONV": -pos})
rr = r[r.index > w.index[0]]
for cost in (0.0, 10.0):
    res = ref.backtest(w, rr, cost)
    print("engine cost", cost, {k: round(res[k], 4) for k in ("annual_return", "volatility", "sharpe", "max_drawdown", "average_turnover")})
print("first z date", z.index[0].date(), "rows", len(rr))
