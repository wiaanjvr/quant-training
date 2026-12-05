import numpy as np
import pandas as pd

from qcheck import check, expect

P = pd.read_parquet("founder_panel.parquet")
F = P[P["founder_stake"] > 0].copy()
F["w"] = F.groupby("date")["founder_stake"].transform(lambda x: x.clip(x.quantile(0.01), x.quantile(0.99)))
G = F.groupby(["date", "sector"])["w"]
F["score"] = ((F["w"] - G.transform("mean")) / G.transform("std")).where(G.transform("count") >= 5)
F["rank"] = G.rank(pct=True)


def spread(column, weights=None):
    d = F[F[column].notna()].copy()
    d["q"] = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    if weights is None:
        legs = d.groupby(["date", "q"])["next_return"].mean().unstack()
    else:
        d["wr"] = d["next_return"] * d[weights]
        sums = d.groupby(["date", "q"])[["wr", weights]].sum()
        legs = (sums["wr"] / sums[weights]).unstack()
    return 12 * (legs[5] - legs[1]).mean()


TOP = F[F.groupby("date")["score"].transform(lambda s: s.rank(pct=True)) > 0.8]
POOLED = (F["founder_stake"].clip(F["founder_stake"].quantile(0.01), F["founder_stake"].quantile(0.99)) != F["w"]).sum()


@check("tech_share_top_score computed")
def e1(s):
    expect.close(s.var("tech_share_top_score"), (TOP["sector"] == "Technology").mean(), tol=0.01, what="tech_share_top_score")


@check("spread_rank computed")
def e2(s):
    expect.close(s.var("spread_rank"), spread("rank"), tol=0.002, what="spread_rank")


@check("spread_vw computed")
def e3(s):
    expect.close(s.var("spread_vw"), spread("score", "mcap"), tol=0.002, what="spread_vw")


@check("pooled_changed computed")
def e4(s):
    expect.close(s.var("pooled_changed"), POOLED, tol=0.5, what="pooled_changed")
