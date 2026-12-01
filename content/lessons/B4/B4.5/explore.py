# Explore: forty rules and the noise they share. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

backtests = pd.read_csv("screen_backtests.csv", index_col="month")    # 36 months x 40 rules, monthly active returns
p = pd.Series(stats.ttest_1samp(backtests, 0.0).pvalue, index=backtests.columns)   # two-sided, one per rule
print(f"{(p < 0.05).sum()} of {len(p)} rules significant at 5%; smallest p-values:")
print(p.sort_values().head(3).round(4).to_string())

rng = np.random.default_rng(20261201)
monthly_te = 0.04 / np.sqrt(12)       # a 4% annual tracking error

# 2,000 families of forty rules with no edge: shape (families, months, rules)
null_families = rng.normal(0.0, monthly_te, size=(2_000, 36, 40))
null_p = stats.ttest_1samp(null_families, 0.0, axis=1).pvalue          # shape (families, rules)

# 2,000 records of one rule with a real edge: 2% a year, an information ratio of 0.5
months = 36
edge_records = rng.normal(0.02 / 12, monthly_te, size=(2_000, months))
edge_p = stats.ttest_1samp(edge_records, 0.0, axis=1).pvalue
print(f"first null family: {(null_p[0] < 0.05).sum()} significant; first edge record: p = {edge_p[0]:.3f}")
