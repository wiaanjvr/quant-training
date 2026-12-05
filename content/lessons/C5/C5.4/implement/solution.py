import numpy as np
import pandas as pd
from scipy.optimize import linprog


def mandate_constraints(universe, mandate):
    """The firm's translation of a mandate into bounds, one equality and labelled inequality rows."""
    tickers = list(universe.index)
    cap = mandate.get("max_position", 1.0)
    excluded = set(mandate.get("exclude", []))
    bounds = [(0.0, 0.0) if t in excluded else (0.0, float(cap)) for t in tickers]
    rows, rhs, names = [], [], []
    if "max_sector" in mandate:
        for sector in sorted(universe["sector"].unique()):
            rows.append((universe["sector"] == sector).to_numpy(dtype=float))
            rhs.append(float(mandate["max_sector"]))
            names.append(f"sector:{sector}")
    if "beta" in mandate:
        low, high = mandate["beta"]
        beta = universe["beta"].to_numpy(dtype=float)
        rows += [-beta, beta]
        rhs += [-float(low), float(high)]
        names += ["beta_floor", "beta_ceiling"]
    A_ub = pd.DataFrame(rows, index=names, columns=tickers, dtype=float) if rows else pd.DataFrame(columns=tickers, dtype=float)
    return {"bounds": bounds,
            "A_eq": pd.DataFrame([np.ones(len(tickers))], index=["budget"], columns=tickers),
            "b_eq": pd.Series([1.0], index=["budget"]),
            "A_ub": A_ub, "b_ub": pd.Series(rhs, index=names, dtype=float)}


def _linprog(c, constraints):
    A_ub = constraints["A_ub"].to_numpy() if len(constraints["A_ub"]) else None
    b_ub = constraints["b_ub"].to_numpy() if len(constraints["b_ub"]) else None
    return linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=constraints["A_eq"].to_numpy(), b_eq=constraints["b_eq"].to_numpy(),
                   bounds=constraints["bounds"], method="highs")


def is_feasible(universe, mandate):
    """True if some portfolio meets every rule: a linear programme with a zero objective."""
    return bool(_linprog(np.zeros(len(universe)), mandate_constraints(universe, mandate)).status == 0)


def attainable_range(universe, mandate, exposure):
    """Lowest and highest exposure'w over the portfolios the mandate allows."""
    constraints = mandate_constraints(universe, mandate)
    x = exposure.reindex(universe.index).to_numpy(dtype=float)
    low, high = _linprog(x, constraints), _linprog(-x, constraints)
    if low.status != 0 or high.status != 0:
        raise ValueError("infeasible: no portfolio meets the mandate")
    return float(low.fun), float(-high.fun)


securities = pd.read_csv("securities.csv").set_index("ticker")
rand = securities[securities["currency"] == "ZAR"].sort_index()
kloofwater = {"max_position": 0.15, "exclude": ["AVP", "CDG"], "max_sector": 0.25, "beta": (0.95, 1.05)}
without_band = {key: value for key, value in kloofwater.items() if key != "beta"}
print("feasible:", is_feasible(rand, kloofwater))
print("vendor beta without the band:", attainable_range(rand, without_band, rand["beta"]))
