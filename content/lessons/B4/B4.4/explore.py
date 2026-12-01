# Explore: one cohort, one test. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

fundamentals = pd.read_csv("fundamentals.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
closes = prices.pivot(index="date", columns="ticker", values="close")
dps = fundamentals.pivot(index="ticker", columns="fiscal_year", values="dividend_per_share")

fiscal_year = 2023
# FY accounts are known on 1 March of the next year; hold for one year from the first trading day of March
start = closes.index[closes.index >= f"{fiscal_year + 1}-03-01"][0]
end = closes.index[closes.index < f"{fiscal_year + 2}-03-01"][-1]
payers = dps.index[dps[fiscal_year - 1] > 0]
returns = (closes.loc[end, payers] / closes.loc[start, payers] - 1)
raised = (dps.loc[payers, fiscal_year] > dps.loc[payers, fiscal_year - 1])

raisers, others = returns[raised], returns[~raised]
result = stats.ttest_ind(raisers, others, equal_var=False)      # Welch, two-sided
print(f"FY{fiscal_year}: {start.date()} to {end.date()}, {len(raisers)} raisers, {len(others)} others")
print(f"mean returns {raisers.mean():.4f} and {others.mean():.4f}, gap {raisers.mean() - others.mean():+.4f}")
print(f"Welch t = {result.statistic:.3f}, df = {result.df:.1f}, two-sided p = {result.pvalue:.3f}")
