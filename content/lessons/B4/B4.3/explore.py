# Explore: one record, one interval, many samples. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

record = pd.read_csv("thursley_record.csv")
active = (record["fund_return"] - record["benchmark_return"]).to_numpy()   # 36 monthly active returns

level = 0.95
n = len(active)
mean, se = active.mean(), active.std(ddof=1) / np.sqrt(n)
t = stats.t.ppf(0.5 + level / 2, df=n - 1)
low, high = mean - t * se, mean + t * se
print(f"{n} months: mean {mean:.5f}, standard error {se:.5f}, t multiplier {t:.3f}")
print(f"annualised {level:.0%} interval: ({12 * low:.4f}, {12 * high:.4f})")

# Records from a manager with no skill and Thursley's tracking error: one record per row
rng = np.random.default_rng(20261201)
n = 36
sims = rng.normal(0.0, active.std(ddof=1), size=(10_000, n))
sim_mean = sims.mean(axis=1)
sim_se = sims.std(axis=1, ddof=1) / np.sqrt(n)
print(f"first simulated record: mean {sim_mean[0]:.5f}, standard error {sim_se[0]:.5f}")
