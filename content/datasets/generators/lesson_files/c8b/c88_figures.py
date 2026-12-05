"""Every figure C8.8 quotes."""
import numpy as np
import pandas as pd

import c8bref as ref

def stats(sp):
    g = (1 + sp).cumprod()
    return dict(months=len(sp), first=sp.index[0].date().isoformat(), annual=round(12 * sp.mean(), 4),
                t=round(sp.mean() / sp.std(ddof=1) * np.sqrt(len(sp)), 2), mdd=round((g / g.cummax() - 1).min(), 4),
                worst=round(sp.min(), 4), worst_on=sp.idxmin().date().isoformat(), negative=int((sp < 0).sum()))

print("== sixty shares")
px = ref.usd_prices()
idx = pd.read_csv(ref.V1 / "market" / "index.csv", parse_dates=["date"]).set_index("date")["level"]
m = ref.month_end_closes(px)
for lb in (3, 6, 12):
    print(f"XS {lb}-1", stats(ref.xs_spread(ref.momentum_scores(m, lb), m)))
sc = ref.momentum_scores(m, 6)
ts = ref.ts_momentum(sc, m)
print("TS 6-1", stats(ts))
ew = m.pct_change(fill_method=None).mean(axis=1).reindex(ts.index)
print("EW market same months annual", round(12 * ew.mean(), 4))
gap = ref.beta_gap(px, idx)
mi = idx.reindex(ref.month_ends(idx.index))
past = (mi / mi.shift(6) - 1).reindex(gap.index)
print("beta gap corr with past 6m market", round(np.corrcoef(gap, past)[0, 1], 4), "after falls", round(gap[past < 0].mean(), 4), (past < 0).sum(), "after rises", round(gap[past >= 0].mean(), 4))
print("== environments")
res = {}
for env in ("bear", "calm_bull", "high_volatility", "regime_change", "rate_shock", "liquidity_crisis"):
    epx, _ = ref.environment(env)
    em = ref.month_end_closes(epx)
    sp = ref.xs_spread(ref.momentum_scores(em, 6), em)
    res[env] = stats(sp)
    mk = pd.read_csv(ref.V1 / "environments" / f"{env}_market.csv", parse_dates=["date"]).set_index("date")["index"]
    g = ref.beta_gap(epx, mk)
    mm = mk.reindex(ref.month_ends(mk.index))
    pp = (mm / mm.shift(6) - 1).reindex(g.index)
    print(env, res[env], "beta corr", round(np.corrcoef(g, pp)[0, 1], 3), "after falls", round(g[pp < 0].mean(), 3) if (pp < 0).any() else None)
ann = [v["annual"] for v in res.values()]
print("env annual min", min(ann), "max", max(ann), "negative", sum(a < 0 for a in ann))

print("== screening")
P = ref.panel("research_panel.parquet")
R = ref.returns_table(P)
P = P.merge(R.stack().rename("last").rename_axis(["date", "company_id"]).reset_index(), on=["date", "company_id"], how="left")
def qspread(frame, col):
    d = frame[frame[col].notna()].sort_values(["date", "company_id"])
    d["q"] = d.groupby("date")[col].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    legs = d.groupby(["return_date", "q"])["next_return"].mean().unstack()
    return legs[5] - legs[1], d
mom, _ = ref.panel, None
sp_m, _ = qspread(P, "mom")
print("mom 12-1 Q5-Q1", stats(sp_m))
P["reversal"] = -P["last"]
sp_r, d = qspread(P, "reversal")
print("reversal Q5-Q1 (losers minus winners)", stats(sp_r))
# long-short reversal weights through the engine
d5 = d[d["q"] == 5]; d1 = d[d["q"] == 1]
w = pd.concat([d5.assign(weight=1 / d5.groupby("date")["company_id"].transform("count")),
               d1.assign(weight=-1 / d1.groupby("date")["company_id"].transform("count"))])
W = w.pivot(index="date", columns="company_id", values="weight").fillna(0.0)
run = ref.backtest(W, R, 0.0, periods_per_year=12)
months = R.index[R.index > W.index[0]]
to = run["turnover"].loc[months].mean()
print("reversal long-short turnover", round(to, 4), "engine mean*12", round(12 * run["net"].loc[months].mean(), 4),
      "break-even bps", round(12 * sp_r.mean() / (12 * to) * 1e4, 2))
# half-life of cheapness
q = P[P["bm"] > 0][["date", "company_id", "bm"]].copy()
q["l"] = np.log(q["bm"])
dates = sorted(P["date"].unique()); pos = {x: i for i, x in enumerate(dates)}
q["i"] = q["date"].map(pos)
q = q.sort_values(["company_id", "date"])
q["dev"] = q["l"] - q.groupby("company_id")["l"].transform("mean")
q["prev"] = q.groupby("company_id")["dev"].shift(1)
q["gap"] = q.groupby("company_id")["i"].diff()
x = q[q["gap"] == 1]
b = np.linalg.lstsq(np.column_stack([np.ones(len(x)), x["prev"]]), x["dev"].to_numpy(), rcond=None)[0]
print("cheapness phi", round(b[1], 4), "half-life", round(np.log(0.5) / np.log(b[1]), 2), "pairs", len(x))
