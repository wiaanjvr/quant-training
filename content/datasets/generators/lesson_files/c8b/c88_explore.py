"""C8.8 exploration: momentum and reversal on both markets, crash months, half-lives."""
import numpy as np
import pandas as pd

import c8bref as ref

P = ref.panel("research_panel.parquet")
R = ref.returns_table(P)
P = P.merge(R.stack().rename("last").rename_axis(["date", "company_id"]).reset_index(), on=["date", "company_id"], how="left")


def qspread(frame, col):
    d = frame[frame[col].notna()].sort_values(["date", "company_id"])
    d["q"] = d.groupby("date")[col].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    legs = d.groupby(["return_date", "q"])["next_return"].mean().unstack()
    return legs[5] - legs[1], legs


for col in ("mom", "last"):
    sp, legs = qspread(P, col)
    print(col, "Q5-Q1 ann", round(12 * sp.mean(), 4), "t", round(sp.mean() / sp.std() * np.sqrt(len(sp)), 2), "months", len(sp),
          "neg months", (sp < 0).sum(), "worst", round(sp.min(), 4), sp.idxmin().date())
    print("   legs ann", (12 * legs.mean()).round(4).to_dict())

# half-life of cheapness: pooled AR(1) of within-company demeaned ln(bm), consecutive months
d = P[P["bm"] > 0][["date", "company_id", "bm"]].copy()
d["lbm"] = np.log(d["bm"])
dates = sorted(P["date"].unique()); pos = {x: i for i, x in enumerate(dates)}
d["i"] = d["date"].map(pos)
d = d.sort_values(["company_id", "date"])
d["dev"] = d["lbm"] - d.groupby("company_id")["lbm"].transform("mean")
d["prev"] = d.groupby("company_id")["dev"].shift(1)
d["gap"] = d.groupby("company_id")["i"].diff()
x = d[(d["gap"] == 1)]
X = np.column_stack([np.ones(len(x)), x["prev"]])
b = np.linalg.lstsq(X, x["dev"].to_numpy(), rcond=None)[0]
print("pooled AR1 of demeaned ln bm: phi", b[1], "half-life months", np.log(0.5) / np.log(b[1]))
# relative to the date's cross-sectional mean too
d["rel"] = d["lbm"] - d.groupby("date")["lbm"].transform("mean")
d["rel"] = d["rel"] - d.groupby("company_id")["rel"].transform("mean")
d["prevrel"] = d.groupby("company_id")["rel"].shift(1)
x = d[(d["gap"] == 1)]
b = np.linalg.lstsq(np.column_stack([np.ones(len(x)), x["prevrel"]]), x["rel"].to_numpy(), rcond=None)[0]
print("relative to market: phi", b[1], "half-life", np.log(0.5) / np.log(b[1]))

print("== sixty shares, monthly")
px = ref.usd_prices()
me = ref.month_ends(px.index)
m = px.loc[me]
mr = m.pct_change(fill_method=None)
idx = pd.read_csv(ref.V1 / "market" / "index.csv", parse_dates=["date"]).set_index("date")["level"]
im = idx.loc[me]
reg = pd.read_csv(ref.V1 / "market" / "regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
for lb in (3, 6, 12):
    sig = m.shift(1) / m.shift(lb) - 1
    rows = {}
    for k in range(len(me) - 1):
        s = sig.iloc[k].dropna()
        if len(s) < 60:
            continue
        r = s.rank(method="first")
        nxt = mr.iloc[k + 1]
        rows[me[k + 1]] = nxt[r[r > 48].index].mean() - nxt[r[r <= 12].index].mean()
    sp = pd.Series(rows)
    g = (1 + sp).cumprod()
    print(f"XS {lb}-1: months {len(sp)} from {sp.index[0].date()} ann {12 * sp.mean():.4f} t {sp.mean() / sp.std() * np.sqrt(len(sp)):.2f} "
          f"mdd {(g / g.cummax() - 1).min():.4f} worst {sp.min():.4f} {sp.idxmin().date()}")
    if lb == 6:
        print(sp.sort_values().head(5).round(4).to_dict())
        mkt = im.pct_change().reindex(sp.index)
        past = (im / im.shift(6) - 1).shift(1).reindex(sp.index)
        print(pd.DataFrame({"mom": sp, "mkt": mkt, "past6": past}).round(4).to_string())
