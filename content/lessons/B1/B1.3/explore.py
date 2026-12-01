# Explore: Naledi's fund mix. Nothing here is graded.
import numpy as np
import pandas as pd
import scipy.linalg

sheets = pd.read_csv("factsheets.csv").set_index("fund_id")
target = np.array([0.60, 0.30, 0.10])                 # equities, bonds, cash

first, second, third = "KCF", "OBA", "FGE"
A = sheets.loc[[first, second, third], ["equity", "bonds", "cash"]].to_numpy().T   # asset classes x funds
print(A)
print("determinant:", np.linalg.det(A), "| condition number:", round(float(np.linalg.cond(A)), 1))

weights = np.linalg.solve(A, target)
print("weights:", weights.round(4), "| they add up to", round(float(weights.sum()), 6))
print("A @ weights:", (A @ weights).round(6))
