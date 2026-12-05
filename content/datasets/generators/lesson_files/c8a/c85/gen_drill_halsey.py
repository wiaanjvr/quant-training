"""R.c8_5_smoothed_valuations: Halsey Property Fund's monthly returns, from appraisals that smooth the true returns.

True monthly returns are independent N(0.005, 0.04); the reported return is 0.65 times last month's reported return
plus 0.35 times this month's true return (appraisers anchor on the last valuation). 72 months to October 2026."""
import sys

import numpy as np
import pandas as pd

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
rng = np.random.default_rng(20261220)
true = rng.normal(0.005, 0.04, 72)
reported = np.zeros(72)
reported[0] = true[0]
for t in range(1, 72):
    reported[t] = 0.65 * reported[t - 1] + 0.35 * true[t]
months = pd.period_range("2020-11", periods=72, freq="M").astype(str)
pd.DataFrame({"month": months, "return": np.round(reported, 6)}).to_csv(f"{OUT}/halsey_monthly.csv", index=False, lineterminator="\n")
r = pd.read_csv(f"{OUT}/halsey_monthly.csv")["return"].to_numpy()
d = r - r.mean()
acf = [float((d[k:] * d[:-k]).sum() / (d * d).sum()) for k in range(1, 7)]
print([round(a, 3) for a in acf], "band", round(1.96 / np.sqrt(72), 3), "std monthly", round(r.std(ddof=1), 4), "true", round(true.std(ddof=1), 4))
