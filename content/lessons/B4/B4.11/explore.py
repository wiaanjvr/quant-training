# Explore: one year, one prior. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

record = pd.read_csv("kittiwake_record.csv")
active = (record["fund_return"] - record["benchmark_return"]).to_numpy()   # twelve monthly active returns

mean = active.mean() * 12                        # annualised mean active return
te = active.std(ddof=1) * np.sqrt(12)            # tracking error, treated as known
s = te / np.sqrt(len(active) / 12)               # standard error of the annual mean: te over sqrt(years)

tau = 0.02                                       # Eleanor's prior: alpha ~ N(0, tau^2)
fee = 0.015
post_var = 1 / (1 / tau**2 + 1 / s**2)
post_mean = post_var * (0 / tau**2 + mean / s**2)
print(f"record: {mean:.4f} a year, standard error {s:.4f}")
print(f"posterior: mean {post_mean:.4f}, sd {np.sqrt(post_var):.4f}; "
      f"P(alpha > fee) = {stats.norm.sf(fee, loc=post_mean, scale=np.sqrt(post_var)):.3f}")
