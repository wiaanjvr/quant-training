"""C8.3: figures for the prose, questions and keys (founder_panel.parquet, published dating)."""
import numpy as np, pandas as pd
import c8ref as R
P = R.panel("founder_panel.parquet")
P["raw"] = P["founder_stake"].where(P["founder_stake"] > 0)
P["score"] = R.founder_score(P)
fam = P[P.raw.notna()]
print("family rows", len(fam), "scored", P.score.notna().sum(), "family tech share", (fam.sector == "Technology").mean())
print("sector counts per date (min over dates):", fam.groupby(["date", "sector"]).size().groupby("sector").min().to_dict())
for col in ("raw", "score"):
    q = R.quintiles(P, col)
    top, bot = q[q.q == 5], q[q.q == 1]
    print(col, "Q5 tech share", round((top.sector == "Technology").mean(), 3), "Q1 tech", round((bot.sector == "Technology").mean(), 3),
          "median mcap Q5/Q1", round(top.mcap.median(), 1), round(bot.mcap.median(), 1),
          "Q5 small share", round(top.assign(small=top.mcap <= top.date.map(P.groupby("date").mcap.median())).small.mean(), 3))
    sp = R.spread(P, col); legs = q.groupby(["date", "q"])["next_return"].mean().unstack()
    print("  EW spread", round(12 * sp.mean(), 4), round(R.t_stat(sp), 2), "legs annual", (12 * legs.mean()).round(4).to_dict())
    vw = q.assign(w=q.mcap * q.next_return).groupby(["date", "q"]).agg(w=("w", "sum"), m=("mcap", "sum"))
    vwl = (vw.w / vw.m).unstack(); vsp = vwl[5] - vwl[1]
    print("  VW spread", round(12 * vsp.mean(), 4), round(R.t_stat(vsp), 2))
    rc = fam.groupby("date").apply(lambda g: g[col].corr(np.log(g.mcap), method="spearman"), include_groups=False).mean()
    print("  corr with log mcap", round(rc, 3))
# winsorising: how many stakes clipped per date on average
w = fam.groupby("date")["raw"].transform(R.winsorise)
print("clipped share", (w != fam.raw).mean(), "max stake", fam.raw.max(), "p99 avg", fam.groupby("date").raw.quantile(0.99).mean())
# pooled (look-ahead) winsorisation: percentiles over all dates
pooled = fam.raw.clip(fam.raw.quantile(0.01), fam.raw.quantile(0.99))
print("pooled differs rows", (pooled != w).sum())
# a named example on 2024-06-28
d = P[(P.date == "2024-06-28") & P.score.notna()]
print("2024-06-28 scored", len(d), d.sort_values("score").tail(3)[["ticker", "sector", "founder_stake", "score"]].to_string())
print(d[d.sector=="Technology"].founder_stake.describe())
