import numpy as np
import pandas as pd

from qcheck import check, expect

LV = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
LAB = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
R = LV.pct_change()


@check("precision_vol_only and recall_vol_only computed")
def e1(s):
    d = pd.DataFrame({"vol": R.rolling(21).std() * np.sqrt(252), "trend": LV / LV.rolling(63).mean() - 1}).dropna()
    f = d["vol"] > 0.20
    st = LAB.reindex(d.index).isin(["bear", "high_volatility"])
    expect.close(s.var("precision_vol_only"), st[f].mean(), rel=1e-6, what="precision_vol_only")
    expect.close(s.var("recall_vol_only"), f[st].mean(), rel=1e-6, what="recall_vol_only")


@check("corr_calm and corr_stress computed")
def e2(s):
    px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    r = px.pct_change().iloc[1:]
    lab = LAB.reindex(r.index)
    def avg(mask):
        c = r[mask].corr().to_numpy()
        return c[~np.eye(len(c), dtype=bool)].mean()
    expect.close(s.var("corr_calm"), avg(lab.isin(["calm", "bull"]).to_numpy()), rel=1e-6, what="corr_calm")
    expect.close(s.var("corr_stress"), avg(lab.isin(["bear", "high_volatility"]).to_numpy()), rel=1e-6, what="corr_stress")


@check("lag_2025 computed")
def e3(s):
    v = R.rolling(21).std() * np.sqrt(252)
    t = LV / LV.rolling(63).mean() - 1
    d = pd.DataFrame({"vol": v, "trend": t}).dropna()
    f = ((d["vol"] > 0.20) | (d["trend"] < 0)).loc["2025-04-24":"2025-05-22"].to_numpy()
    expect.close(s.var("lag_2025"), float(np.flatnonzero(f)[0]), tol=0, what="lag_2025")
