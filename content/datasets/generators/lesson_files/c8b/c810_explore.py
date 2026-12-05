import numpy as np
import pandas as pd

import c8bref as ref

def load(env):
    if env == "v1":
        lv = pd.read_csv(ref.V1 / "market" / "index.csv", parse_dates=["date"]).set_index("date")["level"]
        lab = pd.read_csv(ref.V1 / "market" / "regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
    else:
        m = pd.read_csv(ref.V1 / "environments" / f"{env}_market.csv", parse_dates=["date"]).set_index("date")
        lv, lab = m["index"], m["regime"]
    return lv, lab

def ind(lv, vw=21, tw=63, vth=0.2):
    r = lv.pct_change()
    vol = r.rolling(vw).std() * np.sqrt(252)
    trend = lv / lv.rolling(tw).mean() - 1
    df = pd.DataFrame({"vol": vol, "trend": trend}).dropna()
    df["stress"] = ((df["vol"] > vth) | (df["trend"] < 0)).astype(int)
    return df

rf = ref.daily_rf()
for env in ("v1", "bear", "regime_change", "high_volatility", "calm_bull", "rate_shock", "liquidity_crisis"):
    lv, lab = load(env)
    for vth, tw in ((0.20, 63), (0.25, 63), (0.20, 126)):
        df = ind(lv, 21, tw, vth)
        st = lab.reindex(df.index).isin(["bear", "high_volatility"]).astype(int)
        f = df["stress"]
        r = lv.pct_change().reindex(df.index)
        # switching: hold index when not stressed at previous close
        hold = (1 - f).shift(1).fillna(0)
        sw = hold * r
        bh = r.iloc[1:]
        sw = sw.iloc[1:]
        def m(x):
            g = (1 + x).cumprod(); return round(g.iloc[-1] ** (252 / len(x)) - 1, 4), round(x.mean() / x.std() * np.sqrt(252), 3), round((g / g.cummax() - 1).min(), 4)
        print(env, vth, tw, "flag share", round(f.mean(), 3), "P(stress|flag)", round(st[f == 1].mean(), 3), "P(flag|stress)", round(f[st == 1].mean(), 3) if st.sum() else None,
              "agree", round((f == st).mean(), 3), "switch", m(sw), "buyhold", m(bh))
    print("  index by label", (lv.pct_change().groupby(lab).mean() * 252).round(3).to_dict())
