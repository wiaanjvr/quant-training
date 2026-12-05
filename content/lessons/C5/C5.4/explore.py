# Explore: the Kloofwater Foundation's mandate as linear constraints. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy.optimize import linprog

mandate = {"max_position": 0.15, "exclude": ["AVP", "CDG"], "max_sector": 0.25, "beta": (0.95, 1.05)}

securities = pd.read_csv("securities.csv").set_index("ticker")
universe = securities[securities["currency"] == "ZAR"].sort_index()
tickers, beta = list(universe.index), universe["beta"].to_numpy()
n = len(tickers)
GROUPS = ["budget", "long_only", "max_position", "exclude", "max_sector", "beta_floor", "beta_ceiling"]


def solve(groups, objective=None):
    """A linear programme over the constraint groups listed; returns scipy's result."""
    lower, upper = np.full(n, -np.inf), np.full(n, np.inf)
    A_ub, b_ub, A_eq, b_eq = [], [], [], []
    if "budget" in groups:
        A_eq.append(np.ones(n)); b_eq.append(1.0)
    if "long_only" in groups:
        lower[:] = np.maximum(lower, 0.0)
    if "max_position" in groups:
        upper[:] = np.minimum(upper, mandate["max_position"])
    if "exclude" in groups:
        for t in mandate["exclude"]:
            A_eq.append(np.eye(n)[tickers.index(t)]); b_eq.append(0.0)
    if "max_sector" in groups:
        for sector in sorted(universe["sector"].unique()):
            A_ub.append((universe["sector"] == sector).to_numpy(float)); b_ub.append(mandate["max_sector"])
    if "beta_floor" in groups:
        A_ub.append(-beta); b_ub.append(-mandate["beta"][0])
    if "beta_ceiling" in groups:
        A_ub.append(beta); b_ub.append(mandate["beta"][1])
    return linprog(np.zeros(n) if objective is None else objective, A_ub=np.array(A_ub) if A_ub else None,
                   b_ub=b_ub or None, A_eq=np.array(A_eq) if A_eq else None, b_eq=b_eq or None,
                   bounds=list(zip(lower, upper)), method="highs")


print("feasible:", solve(GROUPS).status == 0)
rest = [g for g in GROUPS if not g.startswith("beta")]
low, high = solve(rest, beta), solve(rest, -beta)
if low.status == 0:
    print(f"beta range under the other rules: {low.fun:.4f} to {-high.fun:.4f}")
else:
    print("no portfolio meets the other rules, whatever its beta")

# the deletion filter: drop each group in turn, keep it dropped if the rest is still infeasible
conflict = list(GROUPS)
for group in GROUPS:
    trial = [g for g in conflict if g != group]
    if solve(trial).status == 2:
        conflict = trial
print("conflicting set:", conflict if solve(GROUPS).status == 2 else "none: the mandate is feasible")
