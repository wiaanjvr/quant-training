"""C8.1: every figure in the prose, questions and keys; and the broker's trial log (master/files/broker_trials.csv)."""
import sys
import numpy as np, pandas as pd
from scipy import stats
z = stats.norm.ppf
def hurdle(m, a=0.05, two=True): return z(1 - a / (2 * m if two else m))
def need(ic, sd, a=0.05, pw=0.8, m=1): return int(np.ceil(((hurdle(m, a) + z(pw)) * sd / ic) ** 2))
def detect(n, sd, a=0.05, pw=0.8, m=1): return (hurdle(m, a) + z(pw)) * sd / np.sqrt(n)
print("understand: need(0.02,0.05)=", need(0.02, 0.05), ((z(0.975)+z(0.8))*2.5)**2)
print("detect(65,0.05)=", detect(65, 0.05), "m=10:", detect(65, 0.05, m=10))
print("hurdle 10, 20, 30:", hurdle(10), hurdle(20), hurdle(30))
print("need(0.02,0.05,m=10)=", need(0.02, 0.05, m=10))
print("q2 need(0.03,0.06)=", need(0.03, 0.06), ((z(0.975)+z(0.8))*2)**2)
print("1-0.95^20", 1 - 0.95 ** 20, "1-0.95^30", 1-0.95**30)
print("power at 65, ic .02 sd .05:", stats.norm.cdf(0.02/(0.05/np.sqrt(65)) - z(0.975)))
# The founder data's actual IC standard deviation, for the debrief only (the plan is written before data)
# Broker's log: 40 variations of a 'family-owned leaders' signal, every one with no true premium, 60 months.
if len(sys.argv) > 1:
    for seed in range(20261210, 20270000):
        rng = np.random.default_rng(seed)
        sd = rng.uniform(0.035, 0.06, 40)
        mean = rng.normal(0.0, sd / np.sqrt(60))
        t = mean / (sd / np.sqrt(60))
        if 3.05 <= t.max() <= 3.2 and np.sort(np.abs(t))[-2] < 2.6 and (np.abs(t) > 1.96).sum() in (2, 3, 4):
            break
    print("seed", seed, np.round(np.sort(t)[-5:], 3))
    names = ["family stake", "founder CEO", "founder chair", "family board seats", "dual-class shares", "insider buying"]
    adj = ["", " within sector", " ranked", " top decile", " equal-weighted", " value-weighted", " ex-financials"]
    rows = []
    k = 0
    for a in names:
        for b in adj:
            if k < 40:
                rows.append((k + 1, a + b, 60, round(mean[k], 5), round(sd[k], 5)))
                k += 1
    log = pd.DataFrame(rows, columns=["trial", "variant", "months", "mean_ic", "ic_sd"])
    head = int(np.argmax(t))
    log["headline"] = log.index == head
    log.to_csv(sys.argv[1], index=False, lineterminator="\n")
    print(log.loc[head])
