"""B1.7 files: the approved funds' exposures by bucket, and Naledi's 300 planning targets.

Targets are the exposures of long-only fund mixes drawn around each risk profile's usual mix, rounded to
four decimals, so that every target can be met exactly with these six funds.
"""
import numpy as np, pandas as pd
out = "/Users/wiaanjvr/Documents/quant-training/content/lessons/B1/B1.7/"
funds = ["KCF", "OBA", "TGF", "WSB", "FGE", "CPIT"]
names = ["Kingsmere Cautious Fund", "Otterburn Balanced Fund (Acc)", "Tolland Growth Fund", "Wenlock Strategic Bond Fund",
         "Fallowfield Global Equity Fund", "Corran Property Investment Trust"]
buckets = ["uk_equity", "overseas_equity", "government_bonds", "corporate_bonds", "property", "cash"]
E = np.array([
    [0.10, 0.15, 0.35, 0.20, 0.00, 0.20],
    [0.20, 0.35, 0.25, 0.15, 0.00, 0.05],
    [0.25, 0.60, 0.04, 0.08, 0.00, 0.03],
    [0.00, 0.00, 0.50, 0.42, 0.00, 0.08],
    [0.07, 0.90, 0.00, 0.00, 0.00, 0.03],
    [0.00, 0.00, 0.00, 0.00, 1.20, -0.20],
])
ex = pd.DataFrame(E, columns=buckets); ex.insert(0, "name", names); ex.insert(0, "fund_id", funds)
import os; os.makedirs(out + "files", exist_ok=True); os.makedirs(out + "apply/files", exist_ok=True)
ex.to_csv(out + "apply/files/fund_exposures.csv", index=False, float_format="%.2f")
ex.to_csv(out + "files/fund_exposures.csv", index=False, float_format="%.2f")
A = E.T                                                   # buckets x funds
mixes = {"conservative": [0.40, 0.15, 0.00, 0.30, 0.05, 0.10],
         "balanced": [0.15, 0.30, 0.15, 0.15, 0.15, 0.10],
         "growth": [0.00, 0.20, 0.40, 0.05, 0.25, 0.10]}
rng = np.random.default_rng(20261201)
rows = []
for i in range(300):
    profile = ["conservative", "balanced", "growth"][i % 3]
    w = rng.dirichlet(np.array(mixes[profile]) * 60 + 0.5)
    b = np.round(A @ w, 4)
    b[-1] = round(1 - b[:-1].sum(), 4)
    rows.append([f"P{i + 1:03d}", profile] + list(b))
T = pd.DataFrame(rows, columns=["portfolio_id", "profile"] + buckets)
T.to_csv(out + "apply/files/planning_targets.csv", index=False, float_format="%.4f")
W = np.linalg.solve(A, T[buckets].to_numpy().T).T
print("min weight", W.min().round(4), "negatives", (W < -1e-9).sum(), "cond", np.linalg.cond(A))
print(T.head(3))
