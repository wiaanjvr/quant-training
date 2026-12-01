# Explore: shuffling labels. Nothing here is graded.
import numpy as np
import pandas as pd

cohorts = pd.read_csv("dividend_cohorts.csv")        # fiscal_year, ticker, sector, raised, next_year_return
fy23 = cohorts[cohorts["fiscal_year"] == 2023]
raisers = fy23.loc[fy23["raised"], "next_year_return"].to_numpy()
others = fy23.loc[~fy23["raised"], "next_year_return"].to_numpy()

rng = np.random.default_rng(20261201)
n_perm = 5_000
observed = raisers.mean() - others.mean()
pooled = np.concatenate([raisers, others])
rows = rng.permuted(np.tile(pooled, (n_perm, 1)), axis=1)       # each row a shuffle of the 54 returns
gaps = rows[:, : len(raisers)].mean(axis=1) - rows[:, len(raisers):].mean(axis=1)
p = (1 + np.sum(np.abs(gaps) >= abs(observed) - 1e-12)) / (n_perm + 1)
print(f"FY2023: {len(raisers)} raisers, {len(others)} others; gap {observed:.4f}; permutation p {p:.3f}")
