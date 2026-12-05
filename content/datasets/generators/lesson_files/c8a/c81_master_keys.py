"""C8.1 Master: the broker's trial log, judged (keys for the brief and debrief)."""
import numpy as np, pandas as pd
from scipy import stats
l = pd.read_csv("out/broker_trials.csv")
t = l.mean_ic / (l.ic_sd / np.sqrt(l.months)); p = 2 * stats.t.sf(t.abs(), l.months - 1)
m = len(l); h = l.index[l.headline][0]
order = np.argsort(p); holm = np.zeros(m, bool)
for k, i in enumerate(order):
    if p[i] <= 0.05 / (m - k): holm[i] = True
    else: break
print("headline", l.variant[h], "t", t[h], "p", p[h], "bonf", min(1, m * p[h]))
print("unadjusted", (p < 0.05).sum(), "expected", m * 0.05, "holm", holm.sum())
hz = stats.norm.ppf(1 - 0.05 / (2 * m)); print("hurdle40", hz, "detectable", (hz + stats.norm.ppf(0.8)) * l.ic_sd[h] / np.sqrt(l.months[h]))
print("passing:", l.variant[p < 0.05].tolist(), t[p < 0.05].round(2).tolist())
