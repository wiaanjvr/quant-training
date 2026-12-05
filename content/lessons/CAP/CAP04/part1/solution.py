import json

import numpy as np
import pandas as pd
from scipy.optimize import linprog


KNOWN_KEYS = {
    "base_currency", "max_position", "max_sector", "exclude", "beta",
    "max_currency", "max_turnover",
}
GROUPS = {
    "budget", "long_only", "max_position", "exclude", "max_sector",
    "beta_floor", "beta_ceiling",
}


def _validated(universe, mandate):
    if universe.index.has_duplicates or not universe.index.name:
        raise ValueError("invalid universe: index must be unique tickers")
    needed = {"sector", "currency", "vendor_beta"}
    if not needed <= set(universe.columns):
        raise ValueError(f"invalid universe: missing columns {sorted(needed - set(universe.columns))}")
    unknown = set(mandate) - KNOWN_KEYS
    if unknown:
        raise ValueError(f"invalid mandate: unknown key(s) {sorted(unknown)}")
    for key in ("max_position", "max_sector"):
        if key in mandate and (not np.isfinite(mandate[key]) or mandate[key] <= 0):
            raise ValueError(f"invalid {key}: expected a positive finite cap")
    if "beta" in mandate:
        lo, hi = mandate["beta"]
        if not (np.isfinite(lo) and np.isfinite(hi) and lo <= hi):
            raise ValueError("invalid beta: use [floor, ceiling] in ascending order")
    for code, cap in mandate.get("max_currency", {}).items():
        if not isinstance(code, str) or not np.isfinite(cap) or cap <= 0:
            raise ValueError("invalid max_currency: every code needs a positive finite cap")
    exclusions = mandate.get("exclude", [])
    if any(ticker not in universe.index for ticker in exclusions):
        raise ValueError("invalid exclude: ticker not in the universe")
    if not np.isfinite(universe["vendor_beta"].to_numpy(float)).all():
        raise ValueError("invalid universe: vendor_beta must be finite")
    return list(universe.index)


def _group_rows(universe, mandate, active):
    tickers = list(universe.index)
    n = len(tickers)
    eq_rows, eq_limits = [], []
    rows, limits, names, bounds = [], [], [], [(None, None) for _ in tickers]
    if "budget" in active:
        eq_rows.append(np.ones(n))
        eq_limits.append(1.0)
    for i in range(n):
        lower = 0.0 if "long_only" in active else None
        upper = None
        if "max_position" in active and "max_position" in mandate:
            upper = float(mandate["max_position"])
        if "exclude" in active and tickers[i] in set(mandate.get("exclude", [])):
            upper = 0.0
        bounds[i] = (lower, upper)
    if "max_sector" in active and "max_sector" in mandate:
        for sector in sorted(set(universe["sector"])):
            rows.append((universe["sector"] == sector).to_numpy(float))
            limits.append(float(mandate["max_sector"]))
            names.append(f"max_sector:{sector}")
    if "beta_floor" in active and "beta" in mandate:
        rows.append(-universe["vendor_beta"].to_numpy(float))
        limits.append(-float(mandate["beta"][0]))
        names.append("beta_floor")
    if "beta_ceiling" in active and "beta" in mandate:
        rows.append(universe["vendor_beta"].to_numpy(float))
        limits.append(float(mandate["beta"][1]))
        names.append("beta_ceiling")
    for code in sorted(mandate.get("max_currency", {})):
        name = f"max_currency:{code}"
        if name in active:
            rows.append((universe["currency"] == code).to_numpy(float))
            limits.append(float(mandate["max_currency"][code]))
            names.append(name)
    return (
        np.asarray(eq_rows, float).reshape(len(eq_rows), n),
        np.asarray(eq_limits, float),
        np.asarray(rows, float).reshape(len(rows), n),
        np.asarray(limits, float),
        bounds,
        names,
    )


def build_constraints(universe, mandate):
    """Flatten a validated mandate into labelled linear constraints and bounds."""
    tickers = _validated(universe, mandate)
    active = {"budget", "long_only"}
    for group in ("max_position", "exclude", "max_sector"):
        if group in mandate and mandate.get(group):
            active.add(group)
    if "beta" in mandate:
        active.update({"beta_floor", "beta_ceiling"})
    active.update(f"max_currency:{code}" for code in mandate.get("max_currency", {}))
    A_eq, b_eq, A_ub, b_ub, bounds, names = _group_rows(universe, mandate, active)
    return {
        "A_eq": A_eq, "b_eq": b_eq, "A_ub": A_ub, "b_ub": b_ub,
        "bounds": bounds, "names": names, "tickers": tickers,
    }


def _groups(universe, mandate):
    groups = ["budget", "long_only"]
    for group in ("max_position", "exclude", "max_sector"):
        if group in mandate and mandate.get(group):
            groups.append(group)
    if "beta" in mandate:
        groups += ["beta_floor", "beta_ceiling"]
    groups += [f"max_currency:{code}" for code in sorted(mandate.get("max_currency", {}))]
    return groups


def _feasible(universe, mandate, groups):
    A_eq, b_eq, A_ub, b_ub, bounds, _ = _group_rows(universe, mandate, set(groups))
    result = linprog(
        np.zeros(len(universe)),
        A_ub=A_ub if len(A_ub) else None,
        b_ub=b_ub if len(b_ub) else None,
        A_eq=A_eq if len(A_eq) else None,
        b_eq=b_eq if len(b_eq) else None,
        bounds=bounds,
        method="highs",
    )
    return result.status != 2


def diagnose_mandate(universe, mandate):
    """Return feasibility, an irreducible conflict and exact one-rule relaxations."""
    _validated(universe, mandate)
    groups = _groups(universe, mandate)
    if _feasible(universe, mandate, groups):
        return {
            "status": "feasible",
            "conflict": [],
            "relaxations": pd.DataFrame(columns=["rule", "current", "required", "increase"]),
        }

    conflict = list(groups)
    for group in list(conflict):
        trial = [item for item in conflict if item != group]
        if not _feasible(universe, mandate, trial):
            conflict.remove(group)

    relaxations = []
    if "max_position" in groups:
        current = float(mandate["max_position"])
        low, high = current, 1.0
        trial = dict(mandate)
        for _ in range(40):
            middle = (low + high) / 2
            trial["max_position"] = middle
            if _feasible(universe, trial, groups):
                high = middle
            else:
                low = middle
        relaxations.append({
            "rule": "max_position",
            "current": current,
            "required": high,
            "increase": high - current,
        })
    return {
        "status": "infeasible",
        "conflict": conflict,
        "relaxations": pd.DataFrame(relaxations, columns=["rule", "current", "required", "increase"]),
    }


universe = pd.read_csv("cap04_universe.csv").set_index("ticker")
with open("cap04_mandate.json", encoding="utf-8") as handle:
    mandate = json.load(handle)
with open("cap04_infeasible_mandate.json", encoding="utf-8") as handle:
    impossible = json.load(handle)

print(build_constraints(universe, mandate)["names"])
diagnosis = diagnose_mandate(universe, impossible)
print(diagnosis["status"], diagnosis["conflict"])
print(diagnosis["relaxations"].to_string(index=False))
