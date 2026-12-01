# Counting the days that should not happen: prob_at_least, poisson_at_least, loss_quantile and outlier_excess,
# to Ingrid's specification.
import numpy as np
import pandas as pd
from scipy import stats

level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().iloc[1:]
THRESHOLD = returns.loc["2024-03-12"]
