# Explore: backtesting the index's daily VaR, and two notes that break VaR's arithmetic. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

model = "historical"     # "historical" (250 returns) or "ewma" (normal, lambda 0.94)
confidence = 0.95
p_default = 0.04         # each note's chance of losing 60%

levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
r = levels.pct_change().iloc[1:]
x = r.to_numpy()
if model == "historical":
    var = np.array([-np.quantile(x[t - 250:t], 1 - confidence) for t in range(250, len(x))])
else:
    ewma = np.sqrt(r.pow(2).ewm(alpha=0.06, adjust=False).mean()).to_numpy()
    var = stats.norm.ppf(confidence) * ewma[249:-1]          # the estimate known the day before
hit = x[250:] < -var
n, k = len(hit), int(hit.sum())
p, phat = 1 - confidence, k / n
lr = -2 * ((n - k) * np.log(1 - p) + k * np.log(p) - (n - k) * np.log(1 - phat) - k * np.log(phat))
after_hit = int((hit[1:] & hit[:-1]).sum())
print(f"{model} {confidence:.0%}: {k} exceedances in {n} days ({phat:.1%}); Kupiec p = {stats.chi2.sf(lr, 1):.3f}; "
      f"{after_hit} came the day after another")

# two independent notes, EUR 1m each: +5% coupon, or -60% with probability p_default
one = {50_000: 1 - p_default, -600_000: p_default}
pair = {100_000: (1 - p_default) ** 2, -550_000: 2 * p_default * (1 - p_default), -1_200_000: p_default ** 2}
for name, dist in (("one note", one), ("the pair", pair)):
    outcomes = sorted(dist, reverse=True)                     # best first, so the cumulative sum runs up the losses
    cumulative = np.cumsum([dist[o] for o in outcomes])
    var95 = -outcomes[int(np.searchsorted(cumulative, 0.95 - 1e-12))]
    print(f"{name}: 95% VaR EUR {var95:,.0f}")
