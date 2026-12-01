# Explore: one day, h days. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

levels = pd.read_csv("index.csv", index_col="date")["level"]
regimes = pd.read_csv("regimes.csv", index_col="date")["regime"]
returns = levels.pct_change().dropna()            # 782 daily simple returns

h = 1                                             # the horizon in days
horizon = levels.iloc[::h].pct_change().dropna()  # non-overlapping h-day returns

daily_sd = returns.std()                          # ddof=1, pandas' default
print(f"{len(horizon)} returns of {h} day(s)")
print(f"sd of the h-day returns {horizon.std():.4f}; daily sd x sqrt(h) {daily_sd * np.sqrt(h):.4f}")
print(f"excess kurtosis: daily {stats.kurtosis(returns):.2f}, h-day {stats.kurtosis(horizon):.2f}, "
      f"if days were independent {stats.kurtosis(returns) / h:.2f}")
