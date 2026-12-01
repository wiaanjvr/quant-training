# Explore: one record, several summaries. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

values = pd.read_csv("model_portfolios.csv", index_col="date", parse_dates=True)["growth"]
r = values.pct_change().dropna()          # 782 daily simple returns
n = len(r)

total = values.iloc[-1] / values.iloc[0] - 1
arithmetic_annual = r.mean() * 252
compound_annual = (1 + total) ** (252 / n) - 1
annual_vol = r.std() * np.sqrt(252)       # pandas' std uses ddof=1

print(f"{n} daily returns, total return {total:.4f}")
print(f"daily mean {r.mean():.6f}, median {r.median():.6f}")
print(f"annual return: arithmetic {arithmetic_annual:.4f}, compound {compound_annual:.4f}")
print(f"annual volatility {annual_vol:.4f}")
print(f"skewness {stats.skew(r):.3f}, excess kurtosis {stats.kurtosis(r):.3f}")

q = 0.05
print(f"{q:.0%} quantile of daily returns {np.quantile(r, q):.5f}, worst day {r.min():.5f}")
