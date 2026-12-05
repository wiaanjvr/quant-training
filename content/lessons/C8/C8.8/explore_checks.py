import numpy as np
import pandas as pd

from qcheck import check, expect

P = pd.read_parquet("research_panel.parquet")
R = P.pivot(index="return_date", columns="company_id", values="next_return")
P = P.merge(R.stack().rename("last").rename_axis(["date", "company_id"]).reset_index(), on=["date", "company_id"], how="left")


def spread(frame, column):
    d = frame[frame[column].notna()].sort_values(["date", "company_id"])
    q = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    legs = d.assign(q=q).groupby(["return_date", "q"])["next_return"].mean().unstack()
    return 12 * (legs[5] - legs[1]).mean()


@check("rev_spread computed")
def e1(s):
    expect.close(s.var("rev_spread"), spread(P.assign(rev=-P["last"]), "rev"), rel=1e-6, what="rev_spread")


@check("mom_12_0 spread computed")
def e2(s):
    expect.close(s.var("spread_12_0"), spread(P.assign(m=(1 + P["mom"]) * (1 + P["last"]) - 1), "m"), rel=1e-6, what="spread_12_0")


@check("mom_value_corr computed")
def e3(s):
    d = P[P["mom"].notna() & (P["bm"] > 0)]
    c = d.groupby("date").apply(lambda g: g["mom"].corr(g["bm"], method="spearman"), include_groups=False).mean()
    expect.close(s.var("mom_value_corr"), c, rel=1e-6, what="mom_value_corr")


@check("half_life_090 computed")
def e4(s):
    expect.close(s.var("half_life_090"), np.log(0.5) / np.log(0.90), rel=1e-6, what="half_life_090")
