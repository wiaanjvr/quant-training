# Reconciling three years of interest: rates_in_force, accumulated_rate, running_accumulation, interest,
# trapezoid_accumulation and RECONCILED, to Dev's specification.
import numpy as np
import pandas as pd

curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
