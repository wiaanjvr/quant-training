import itertools

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv").set_index("ticker")
RAND = _sec[_sec["currency"] == "ZAR"].sort_index()
KLOOF = {"max_position": 0.15, "exclude": ["AVP", "CDG"], "max_sector": 0.25, "beta": (0.95, 1.05)}
ORDER = ["budget", "long_only", "max_position", "exclude", "max_sector", "beta_floor", "beta_ceiling"]
FIELDS = {"max_beta": "number", "conflict_size": "number", "long_only_in_conflict": "bool", "sector_cap_needed": "number",
          "position_cap_needed": "number", "beta_floor_needed": "number", "recommendation": "text"}


def groups_of(mandate):
    key = {"max_position": "max_position", "exclude": "exclude", "max_sector": "max_sector", "beta_floor": "beta",
           "beta_ceiling": "beta"}
    return [g for g in ORDER if g in ("budget", "long_only") or key[g] in mandate]


def lp(universe, mandate, groups, c=None):
    """The selected groups as one linear programme (an independent statement of the brief's table)."""
    tickers = list(universe.index)
    n = len(tickers)
    beta = universe["beta"].to_numpy(dtype=float)
    lo = 0.0 if "long_only" in groups else None
    hi = mandate["max_position"] if "max_position" in groups else None
    bounds = [(lo, hi)] * n
    if "exclude" in groups:
        bounds = [(0.0, 0.0) if t in mandate["exclude"] else b for t, b in zip(tickers, bounds)]
    A_eq = [np.ones(n)] if "budget" in groups else []
    rows, rhs = [], []
    if "max_sector" in groups:
        for sector in set(universe["sector"]):
            rows.append(np.array([float(universe.loc[t, "sector"] == sector) for t in tickers])); rhs.append(mandate["max_sector"])
    if "beta_floor" in groups:
        rows.append(-beta); rhs.append(-mandate["beta"][0])
    if "beta_ceiling" in groups:
        rows.append(beta); rhs.append(mandate["beta"][1])
    return linprog(np.zeros(n) if c is None else c, A_ub=np.array(rows) if rows else None, b_ub=rhs or None,
                   A_eq=np.array(A_eq) if A_eq else None, b_eq=[1.0] if A_eq else None, bounds=bounds, method="highs")


def feasible(universe, mandate, groups):
    return lp(universe, mandate, groups).status == 0


def relaxed(universe, mandate, rule, value):
    m = dict(mandate)
    if rule in ("beta_floor", "beta_ceiling"):
        low, high = m["beta"]
        m["beta"] = (value, high) if rule == "beta_floor" else (low, value)
    else:
        m[rule] = value
    return feasible(universe, m, groups_of(m))


def is_conflict(s, universe, mandate, label):
    got = s.call("conflicting_rules", universe, mandate)
    present = groups_of(mandate)
    expect.true(isinstance(got, list) and all(g in present for g in got) and got == [g for g in present if g in got],
                f"`conflicting_rules({label})` should be a list of the mandate's group names in the table's order; it "
                f"returned {short(got)}.")
    expect.true(len(got) > 0 and not feasible(universe, mandate, got),
                f"`conflicting_rules({label})` returned {got}, but those groups together allow a portfolio.")
    for g in got:
        rest = [x for x in got if x != g]
        expect.true(feasible(universe, mandate, rest),
                    f"`conflicting_rules({label})` returned {got}, but without '{g}' the rest still allow no portfolio, so "
                    "the set is not irreducible.")
    return got


@check("Kloofwater's conflict", concept="opt.infeasibility",
       feedback="Deletion filter: start with every group and drop each in turn, keeping it dropped while the rest stays "
       "infeasible. The result must be infeasible with every smaller selection feasible.")
def kloofwater(s):
    got = is_conflict(s, RAND, KLOOF, "rand_universe, kloofwater")
    expect.equal(got, ["budget", "max_position", "exclude", "max_sector", "beta_floor"], what="conflicting_rules(rand_universe, kloofwater)")


@check("Conflicts in other universes", concept="opt.mandate_constraints",
       feedback="Each group means exactly what the table says. Without long-only a weight may be negative but still at most "
       "the position limit; an exclusion stays a weight of exactly zero.")
def others(s):
    gbp = _sec[_sec["currency"] == "GBP"].sort_index()
    is_conflict(s, gbp, {"max_position": 0.15, "exclude": ["BRE", "MDO"], "max_sector": 0.25, "beta": (0.85, 1.0)},
                "sterling universe, a beta ceiling of 1.0")
    is_conflict(s, RAND, {"max_position": 0.1, "exclude": ["AVP", "CDG"], "max_sector": 0.25}, "rand_universe, a 10% cap")


@check("A feasible mandate has no conflict", category="edge", concept="opt.infeasibility",
       feedback="If some portfolio meets every rule, return an empty list.")
def none(s):
    expect.equal(s.call("conflicting_rules", RAND, dict(KLOOF, beta=(0.9, 1.05))), [],
                 what="conflicting_rules(rand_universe, floor 0.90)")


@check("The smallest relaxation of each rule", concept="opt.linear_constraints",
       feedback="Hold every other rule and make this rule's limit a variable: the lowest common cap, the highest floor or "
       "the lowest ceiling at which a portfolio exists. A linear programme gives it exactly.")
def relaxations(s):
    for rule in ("max_position", "max_sector", "beta_floor"):
        got = s.call("smallest_relaxation", RAND, KLOOF, rule)
        expect.true(isinstance(got, (int, float, np.floating)), f"`smallest_relaxation(..., '{rule}')` should be a number; it is {short(got)}.")
        step = 1e-6 if rule != "beta_floor" else -1e-6
        expect.true(relaxed(RAND, KLOOF, rule, float(got) + step), f"`smallest_relaxation(rand_universe, kloofwater, "
                    f"'{rule}')` gave {got}, but the mandate is still infeasible just past that limit.")
        expect.true(not relaxed(RAND, KLOOF, rule, float(got) - step), f"`smallest_relaxation(rand_universe, kloofwater, "
                    f"'{rule}')` gave {got}, but a smaller change already works: it is not the smallest relaxation.")


@check("Relaxations that cannot help, and mandates that need none", category="edge", concept="opt.infeasibility",
       feedback="When the conflict does not involve the rule, no value of its limit restores a portfolio: raise ValueError. "
       "When the mandate is already feasible, return the current limit.")
def edges(s):
    tight = {"max_position": 0.08, "beta": (0.5, 1.5)}
    expect.raises(ValueError, s.fn("smallest_relaxation"), RAND, tight, "beta_floor", what="smallest_relaxation(rand_universe, a 8% cap, 'beta_floor')")
    capacity = dict(KLOOF, max_position=0.08)
    expect.raises(ValueError, s.fn("smallest_relaxation"), RAND, capacity, "max_sector",
                  what="smallest_relaxation(rand_universe, kloofwater with an 8% cap, 'max_sector')")
    expect.close(s.call("smallest_relaxation", RAND, tight, "max_position"), 1 / 12, tol=1e-6,
                 what="smallest_relaxation(rand_universe, a 8% cap, 'max_position')")
    expect.close(s.call("smallest_relaxation", RAND, dict(KLOOF, beta=(0.9, 1.05)), "max_sector"), 0.25, tol=1e-12,
                 what="smallest_relaxation(rand_universe, floor 0.90, 'max_sector')")


@check("FINDINGS: the options for the trustees", concept="opt.mandate_constraints",
       feedback="max_beta: maximise beta under every rule except the band. The three relaxations are those of the "
       "Kloofwater mandate; the conflict's size and whether it includes long-only come from your conflicting set.")
def findings(s):
    found = s.findings(FIELDS)
    rest = [g for g in groups_of(KLOOF) if not g.startswith("beta")]
    expect.close(found["max_beta"], -lp(RAND, KLOOF, rest, c=-RAND["beta"].to_numpy()).fun, tol=1e-6, what='FINDINGS["max_beta"]')
    expect.equal(int(found["conflict_size"]), 5, what='FINDINGS["conflict_size"]')
    expect.equal(bool(found["long_only_in_conflict"]), False, what='FINDINGS["long_only_in_conflict"]')
    for key, rule, sign in (("sector_cap_needed", "max_sector", 1), ("position_cap_needed", "max_position", 1),
                            ("beta_floor_needed", "beta_floor", -1)):
        value = float(found[key])
        expect.true(relaxed(RAND, KLOOF, rule, value + sign * 1e-6) and not relaxed(RAND, KLOOF, rule, value - sign * 1e-6),
                    f'FINDINGS["{key}"] = {value} is not the smallest relaxation of {rule} (to 1e-6).')
