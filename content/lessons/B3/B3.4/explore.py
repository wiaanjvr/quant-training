# Explore: how bad is a bad day? Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().iloc[1:].to_numpy()     # 782 simple daily returns

threshold = -0.0455                                   # about the loss of 12 March 2024
mean, sd = returns.mean(), returns.std(ddof=1)
p_normal = stats.norm(mean, sd).cdf(threshold)        # P(X <= threshold) under the fitted normal
observed = int((returns <= threshold).sum())

print(f"Normal model: P(day <= {threshold:.2%}) = {p_normal:.2e}, once in {1 / (252 * p_normal):,.0f} years")
print(f"Observed: {observed} such days in {len(returns)}")
