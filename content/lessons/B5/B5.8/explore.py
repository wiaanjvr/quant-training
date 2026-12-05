# Explore: the tail of the index's daily losses. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
losses = -level.pct_change().dropna()            # a loss is the negative of the daily simple return
n = len(losses)

q = 0.95                                          # the threshold is this quantile of the losses
u = np.quantile(losses, q)
exceedances = (losses[losses > u] - u).to_numpy()
xi, _, sigma = stats.genpareto.fit(exceedances, floc=0)     # genpareto's c is the shape xi

one_in_fifty_years = 1 - 1 / (50 * 252)
var = u + sigma / xi * ((n / len(exceedances) * (1 - one_in_fifty_years)) ** (-xi) - 1)
print(f"threshold {u:.4f} ({len(exceedances)} exceedances): xi = {xi:.3f}, sigma = {sigma:.5f}")
print(f"one-in-fifty-year daily loss: {var:.4f}; worst day in the data: {losses.max():.4f}")
