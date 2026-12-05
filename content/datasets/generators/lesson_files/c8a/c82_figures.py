"""C8.2: figures for the prose, questions, explore and keys; and Dev's dataset for the Master."""
import sys
import json
import numpy as np, pandas as pd
import c8ref as R
P = R.panel(); F = R.founders()
man = json.load(open(R.V1 / "screening" / "manifest.json"))
fate = {t: f for t, _, f in man["defects"]["delisted"]["rows"]}
first = F.groupby("company_id").head(1).copy(); first["fate"] = first["ticker"].map(fate).fillna("listed")
print("founder-led at first row by fate:", first.groupby("fate")["founder_ceo"].agg(["mean", "sum", "count"]).round(3).to_dict())
print("overall", first.founder_ceo.mean())
ar = F[F.source == "annual_report"]; ye = ar[ar.effective_on.dt.month.eq(12) & ar.effective_on.dt.day.eq(31)]
print("year-end rows lag days median", (ye.published_on - ye.effective_on).dt.days.median(), "min", (ye.published_on - ye.effective_on).dt.days.min(), "max", (ye.published_on - ye.effective_on).dt.days.max())
sd = F[(F.founder_ceo == 0) & (F.groupby("company_id").founder_ceo.shift() == 1)]
print("step downs", len(sd), "lag median", (sd.published_on - sd.effective_on).dt.days.median(), "by source", sd.source.value_counts().to_dict())
for on in ("published_on", "effective_on"):
    S = R.state(P, F, on); S["raw"] = S["founder_stake"].where(S["founder_stake"] > 0)
    for who, sub in (("all", S), ("surv", S[S.survivor])):
        ic = R.ic_series(sub, "raw"); print(on, who, round(ic.mean(), 5), round(R.t_stat(ic), 3), len(ic))
# explore experiment: failed share among founder-led companies in the panel's universe
S = R.state(P, F, "published_on")
d = S[S.date == "2024-06-28"]
print("2024-06-28: founder-led share", d.founder_ceo.mean(), "family", (d.founder_stake > 0).sum(), "rows", len(d), "unknown", d.founder_ceo.isna().sum())
E = R.state(P, F, "effective_on"); e = E[E.date == "2024-06-28"]
print("effective: founder-led share", e.founder_ceo.mean(), "family", (e.founder_stake > 0).sum())
diff = (S.founder_stake.fillna(-1) != E.founder_stake.fillna(-1)) | (S.founder_ceo.fillna(-1) != E.founder_ceo.fillna(-1))
print("company-months where datings disagree", diff.sum(), "of", len(S))
print("delisted companies in panel", P[~P.survivor].company_id.nunique(), "company-months", (~P.survivor).sum())
