# Counting bad days: day_space, bad_days, share_at_least_one and union_report, to Camille's specification.
import numpy as np
import pandas as pd

prices = pd.read_csv("prices.csv", parse_dates=["date"])
FOUNDATION = ["FLM", "CFA", "QWL", "GWC", "LWO"]
