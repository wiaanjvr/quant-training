"""The founder signal's figures on the shipped panels (C8.2 to C8.4 prose and keys)."""
import numpy as np, pandas as pd
import c8ref as R
P = R.panel(); F = R.founders()
for on in ("published_on", "effective_on"):
    S = R.state(P, F, on)
    S["raw"] = S["founder_stake"].where(S["founder_stake"] > 0)
    for who, sub in (("all", S), ("surv", S[S.survivor])):
        ic = R.ic_series(sub, "raw"); sp = R.spread(sub, "raw")
        k = sub[sub.founder_ceo.notna()].groupby(["date","founder_ceo"])["next_return"].mean().unstack(); d = k[1.0]-k[0.0]
        print(on, who, "IC", round(ic.mean(),4), round(R.t_stat(ic),2), "spread", round(12*sp.mean(),4), round(R.t_stat(sp),2), "fl", round(12*d.mean(),4), round(R.t_stat(d),2))
S = R.state(P, F); S["score"] = R.founder_score(S); S["raw"] = S["founder_stake"].where(S["founder_stake"] > 0)
ic = R.ic_series(S, "score"); print("score IC", round(ic.mean(),4), round(ic.std(),4), round(R.t_stat(ic),2), round(R.nw_t(ic),2))
sp = R.spread(S, "score"); print("score spread", round(12*sp.mean(),4), round(R.t_stat(sp),2))
S["neut"] = R.neutralise(S, "score"); icn = R.ic_series(S, "neut"); print("neut IC", round(icn.mean(),4), round(R.t_stat(icn),2), round(R.nw_t(icn),2))
fm = R.fama_macbeth(S, "score"); print("FM", round(fm.mean(),5), round(R.t_stat(fm),2), round(R.nw_t(fm),2))
icr = R.ic_series(S, "raw"); print("raw IC", round(icr.mean(),4), round(icr.std(),4), round(R.t_stat(icr),2), round(R.nw_t(icr),2))
