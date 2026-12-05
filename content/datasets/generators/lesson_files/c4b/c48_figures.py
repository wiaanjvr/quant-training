"""Figures quoted in C4.8's prose."""
import numpy as np, pandas as pd
P = pd.read_parquet("out/panel.parquet")
F = pd.read_csv("out/factors_monthly.csv", parse_dates=["date"]).set_index("date")
def spread(panel, signal="bm", weight="value"):
    out = {}
    for date, d in panel.dropna(subset=[signal, "next_return"]).groupby("date"):
        lo, hi = d[signal].quantile([0.3, 0.7])
        def leg(x):
            w = x["mcap"] if weight == "value" else np.ones(len(x))
            return np.average(x["next_return"], weights=w)
        out[date] = leg(d[d[signal] >= hi]) - leg(d[d[signal] <= lo])
    return pd.Series(out)
for label, s in [("value vw", spread(P)), ("value ew", spread(P, weight="equal")), ("value ew survivors", spread(P[P.survivor], weight="equal")), ("value vw survivors", spread(P[P.survivor]))]:
    print(label, round(12 * s.mean(), 4), round(s.mean() / s.std() * np.sqrt(len(s)), 2), len(s))
for c in ["MKT_RF", "SMB", "HML"]:
    x = F[c].dropna(); print(c, len(x), round(12 * x.mean(), 4), round(x.mean() / x.std() * np.sqrt(len(x)), 2), round(x.std() * np.sqrt(12), 4))
print("corr SMB HML", round(F.SMB.corr(F.HML), 3))
