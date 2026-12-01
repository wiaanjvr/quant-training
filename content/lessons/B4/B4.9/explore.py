# Explore: three years, resampled. Nothing here is graded.
import numpy as np
import pandas as pd

funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
nav = funds[funds["fund_id"] == "HAEF"].set_index("date")["nav"]
r = nav.pct_change().dropna().to_numpy()          # Halberd's 782 daily simple returns
n = len(r)

rng = np.random.default_rng(20261201)
idx = rng.integers(0, n, size=(2_000, n))         # one resample per row
means = r[idx].mean(axis=1)
print(f"bootstrap se of the mean: {means.std():.6f}; formula: {r.std() / np.sqrt(n):.6f}")
