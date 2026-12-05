# Explore: two sleeves that fall together. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

prices = pd.read_csv("prices.csv", parse_dates=["date"])
sectors = pd.read_csv("securities.csv").set_index("ticker")["sector"]
returns = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()

# Each sleeve: the equal-weighted average of its sector's six daily simple returns (listing currencies)
sleeves = pd.DataFrame({name: returns[sectors.index[sectors == name]].mean(axis=1)
                        for name in ("Financials", "Real Estate")})
regimes = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"].reindex(sleeves.index)

u = sleeves.rank().to_numpy() / (len(sleeves) + 1)          # pseudo-observations
tau = stats.kendalltau(sleeves["Financials"], sleeves["Real Estate"])[0]
rho = np.sin(np.pi / 2 * tau)
print(f"Pearson {sleeves.corr().iloc[0, 1]:.3f}, Kendall tau {tau:.3f}, copula correlation {rho:.3f}")
