import numpy as np
import pandas as pd

import c8bref as ref

def run(px, mk, lb=6, n=12, win=126):
    me = ref.month_ends(px.index)
    m = px.loc[me]
    sig = m.shift(1) / m.shift(lb) - 1
    r = px.pct_change(fill_method=None)
    mr = mk.pct_change()
    out = []
    for k, d in enumerate(me[:-1]):
        s = sig.loc[d].dropna()
        if len(s) < len(px.columns):
            continue
        i = px.index.get_loc(d)
        if i < win:
            continue
        rr = r.iloc[i - win + 1:i + 1]
        mm = mr.iloc[i - win + 1:i + 1]
        beta = rr.apply(lambda c: np.cov(c, mm)[0, 1] / mm.var())
        rk = s.rank(method="first")
        bw = beta[rk[rk > len(s) - n].index].mean(); bl = beta[rk[rk <= n].index].mean()
        past = mk.loc[d] / mk.loc[me[max(0, k - lb)]] - 1
        out.append((d, bw - bl, past))
    o = pd.DataFrame(out, columns=["date", "beta_gap", "past"]).set_index("date")
    return o

for env in ("v1", "bear", "regime_change", "high_volatility", "calm_bull"):
    if env == "v1":
        px = ref.usd_prices(); mk = pd.read_csv(ref.V1 / "market" / "index.csv", parse_dates=["date"]).set_index("date")["level"]
    else:
        px, _ = ref.environment(env)
        mk = pd.read_csv(ref.V1 / "environments" / f"{env}_market.csv", parse_dates=["date"]).set_index("date")["index"]
    o = run(px, mk)
    print(env, "corr(beta gap, past market)", round(o.corr().iloc[0, 1], 3), "gap after falls", round(o[o.past < 0].beta_gap.mean(), 3), "after rises", round(o[o.past >= 0].beta_gap.mean(), 3), len(o))
