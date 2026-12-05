import numpy as np
import pandas as pd
from scipy.optimize import linprog

ORDER = ["budget", "long_only", "max_position", "exclude", "max_sector", "beta_floor", "beta_ceiling"]
KEYS = {"max_position": "max_position", "exclude": "exclude", "max_sector": "max_sector", "beta_floor": "beta",
        "beta_ceiling": "beta"}


def present(mandate):
    return [g for g in ORDER if g in ("budget", "long_only") or KEYS[g] in mandate]


def program(universe, mandate, groups, extra=None):
    """Bounds and constraint rows for the selected groups; `extra` = (rule, True) makes that rule's limit a variable."""
    n = len(universe)
    beta = universe["beta"].to_numpy(dtype=float)
    lower = [0.0 if "long_only" in groups else None] * n
    upper = [mandate["max_position"] if "max_position" in groups else None] * n
    A_eq, b_eq, A_ub, b_ub = [], [], [], []
    if "budget" in groups:
        A_eq.append(np.ones(n)); b_eq.append(1.0)
    if "exclude" in groups:
        for t in mandate["exclude"]:
            A_eq.append((universe.index == t).astype(float)); b_eq.append(0.0)
    if "max_sector" in groups:
        for sector in sorted(universe["sector"].unique()):
            A_ub.append((universe["sector"] == sector).to_numpy(dtype=float)); b_ub.append(mandate["max_sector"])
    if "beta_floor" in groups:
        A_ub.append(-beta); b_ub.append(-mandate["beta"][0])
    if "beta_ceiling" in groups:
        A_ub.append(beta); b_ub.append(mandate["beta"][1])
    return lower, upper, A_eq, b_eq, A_ub, b_ub


def solve(c, lower, upper, A_eq, b_eq, A_ub, b_ub):
    return linprog(c, A_ub=np.array(A_ub) if A_ub else None, b_ub=b_ub or None, A_eq=np.array(A_eq) if A_eq else None,
                   b_eq=b_eq or None, bounds=list(zip(lower, upper)), method="highs")


def feasible(universe, mandate, groups):
    return solve(np.zeros(len(universe)), *program(universe, mandate, groups)).status == 0


def conflicting_rules(universe, mandate):
    groups = present(mandate)
    if feasible(universe, mandate, groups):
        return []
    keep = list(groups)
    for g in groups:
        trial = [x for x in keep if x != g]
        if not feasible(universe, mandate, trial):
            keep = trial
    return keep


def smallest_relaxation(universe, mandate, rule):
    groups = present(mandate)
    if feasible(universe, mandate, groups):
        return {"max_position": mandate.get("max_position"), "max_sector": mandate.get("max_sector"),
                "beta_floor": mandate["beta"][0] if "beta" in mandate else None,
                "beta_ceiling": mandate["beta"][1] if "beta" in mandate else None}[rule]
    others = [g for g in groups if g != rule]
    n = len(universe)
    beta = universe["beta"].to_numpy(dtype=float)
    if rule in ("beta_floor", "beta_ceiling"):
        result = solve(-beta if rule == "beta_floor" else beta, *program(universe, mandate, others))
        if result.status != 0:
            raise ValueError(f"relaxing {rule} alone cannot make the mandate feasible")
        return float(-result.fun if rule == "beta_floor" else result.fun)
    lower, upper, A_eq, b_eq, A_ub, b_ub = program(universe, mandate, others)
    A_eq = [np.r_[row, 0.0] for row in A_eq]
    A_ub = [np.r_[row, 0.0] for row in A_ub]
    if rule == "max_sector":
        for sector in sorted(universe["sector"].unique()):
            A_ub.append(np.r_[(universe["sector"] == sector).to_numpy(dtype=float), -1.0]); b_ub.append(0.0)
    else:
        for i in range(n):
            A_ub.append(np.r_[np.eye(n)[i], -1.0]); b_ub.append(0.0)
    result = solve(np.r_[np.zeros(n), 1.0], lower + [None], upper + [None], A_eq, b_eq, A_ub, b_ub)
    if result.status != 0:
        raise ValueError(f"relaxing {rule} alone cannot make the mandate feasible")
    return float(result.fun)


securities = pd.read_csv("securities.csv").set_index("ticker")
rand = securities[securities["currency"] == "ZAR"].sort_index()
kloofwater = {"max_position": 0.15, "exclude": ["AVP", "CDG"], "max_sector": 0.25, "beta": (0.95, 1.05)}
conflict = conflicting_rules(rand, kloofwater)
max_beta = -solve(-rand["beta"].to_numpy(), *program(rand, kloofwater, [g for g in present(kloofwater) if not g.startswith("beta")])).fun
print(conflict, max_beta)

FINDINGS = {
    "max_beta": float(max_beta),
    "conflict_size": len(conflict),
    "long_only_in_conflict": "long_only" in conflict,
    "sector_cap_needed": smallest_relaxation(rand, kloofwater, "max_sector"),
    "position_cap_needed": smallest_relaxation(rand, kloofwater, "max_position"),
    "beta_floor_needed": smallest_relaxation(rand, kloofwater, "beta_floor"),
    "recommendation": "The exclusion, the 15% company cap, the 25% sector cap and the 0.95 beta floor cannot hold "
                      "together in rand-listed shares. Keep the exclusion and choose one: a beta floor of 0.93, a sector "
                      "cap of 29% or a company cap of 16.4%; we would suggest the floor, which is a model number.",
}
print(FINDINGS)
