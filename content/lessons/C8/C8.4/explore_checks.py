import numpy as np
import pandas as pd

from qcheck import check, expect

P = pd.read_parquet("signal_panel.parquet")
DATES = sorted(P["date"].unique())
RET = P.set_index(["date", "company_id"])["next_return"]


def ic(column, horizon=1, frame=P):
    out = []
    for k, d in enumerate(DATES):
        if k + horizon - 1 >= len(DATES):
            continue
        day = frame[(frame["date"] == d) & frame[column].notna()]
        r = RET.reindex(pd.MultiIndex.from_arrays([[DATES[k + horizon - 1]] * len(day), day["company_id"]])).to_numpy()
        ok = ~np.isnan(r)
        if ok.sum() >= 2:
            x, y = pd.Series(day[column].to_numpy()[ok]).rank(), pd.Series(r[ok]).rank()
            out.append(np.corrcoef(x, y)[0, 1])
    return float(np.mean(out))


def size_neutral():
    f = P[P["signal"].notna()].copy()
    f["res"] = np.nan
    for d, g in f.groupby("date"):
        x = np.log(g["mcap"]); x = (x - x.mean()) / x.std(ddof=1)
        X = np.column_stack([np.ones(len(g)), x])
        f.loc[g.index, "res"] = g["signal"].to_numpy() - X @ np.linalg.lstsq(X, g["signal"].to_numpy(), rcond=None)[0]
    return ic("res", frame=f)


def mean_corr(column):
    d = P[P["signal"].notna() & P[column].notna()]
    return d.groupby("date").apply(lambda g: g["signal"].corr(g[column], method="spearman"), include_groups=False).mean()


@check("ic_score computed")
def e1(s):
    expect.close(s.var("ic_score"), ic("score"), tol=3e-4, what="ic_score")


@check("ic_6 computed")
def e2(s):
    expect.close(s.var("ic_6"), ic("signal", 6), tol=3e-4, what="ic_6")


@check("ic_size_neutral computed")
def e3(s):
    expect.close(s.var("ic_size_neutral"), size_neutral(), tol=1e-3, what="ic_size_neutral")


@check("corr_value and corr_quality computed")
def e4(s):
    expect.close(s.var("corr_value"), mean_corr("bm"), tol=0.01, what="corr_value")
    expect.close(s.var("corr_quality"), mean_corr("roe"), tol=0.01, what="corr_quality")
