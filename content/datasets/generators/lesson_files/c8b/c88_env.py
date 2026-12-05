import numpy as np
import pandas as pd

import c8bref as ref

def xs(px, lb=6, n=12):
    me = ref.month_ends(px.index)
    m = px.loc[me]
    mr = m.pct_change(fill_method=None)
    sig = m.shift(1) / m.shift(lb) - 1
    rows = {}
    for k in range(len(me) - 1):
        s = sig.iloc[k].dropna()
        if len(s) < len(px.columns):
            continue
        r = s.rank(method="first")
        nxt = mr.iloc[k + 1]
        rows[me[k + 1]] = nxt[r[r > len(s) - n].index].mean() - nxt[r[r <= n].index].mean()
    return pd.Series(rows)

for env in ("v1", "bear", "regime_change", "high_volatility", "calm_bull", "liquidity_crisis", "rate_shock"):
    if env == "v1":
        px = ref.usd_prices(); mk = pd.read_csv(ref.V1 / "market" / "index.csv", parse_dates=["date"]).set_index("date")["level"]
        lab = pd.read_csv(ref.V1 / "market" / "regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
    else:
        px, _ = ref.environment(env)
        mm = pd.read_csv(ref.V1 / "environments" / f"{env}_market.csv", parse_dates=["date"]).set_index("date")
        mk, lab = mm["index"], mm["regime"]
    sp = xs(px)
    g = (1 + sp).cumprod()
    dd = g / g.cummax() - 1
    me = sp.index
    mret = mk.reindex(ref.month_ends(mk.index)).pct_change().reindex(me)
    past = (mk.reindex(ref.month_ends(mk.index)) / mk.reindex(ref.month_ends(mk.index)).shift(6) - 1).shift(1).reindex(me)
    worst = sp.nsmallest(3)
    print(f"{env:16s} ann {12*sp.mean():+.4f} t {sp.mean()/sp.std()*np.sqrt(len(sp)):+.2f} mdd {dd.min():.4f} trough {dd.idxmin().date()} worst {[(d.date().isoformat(), round(v,4), round(mret[d],4), round(past[d],4)) for d, v in worst.items()]}")
    bear_past = past < 0
    if bear_past.sum() > 3:
        b1 = np.polyfit(mret[bear_past], sp[bear_past], 1)[0]
        b2 = np.polyfit(mret[~bear_past], sp[~bear_past], 1)[0]
        print(f"     beta after falls {b1:+.2f} ({bear_past.sum()} months), after rises {b2:+.2f}")
