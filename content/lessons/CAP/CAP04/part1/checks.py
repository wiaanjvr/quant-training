import json

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short


U = pd.read_csv("cap04_universe.csv").set_index("ticker")
M = json.load(open("cap04_mandate.json", encoding="utf-8"))
I = json.load(open("cap04_infeasible_mandate.json", encoding="utf-8"))
TOL = 1e-7


def active_model(universe, mandate, groups):
    n = len(universe)
    Aeq, beq, G, h = [], [], [], []
    bounds = [(None, None)] * n
    if "budget" in groups:
        Aeq, beq = [np.ones(n)], [1.0]
    for i in range(n):
        bounds[i] = (
            0.0 if "long_only" in groups else None,
            0.0 if ("exclude" in groups and universe.index[i] in mandate.get("exclude", []))
            else mandate.get("max_position") if "max_position" in groups else None,
        )
    if "max_sector" in groups and "max_sector" in mandate:
        for sector in sorted(set(universe["sector"])):
            G.append((universe["sector"] == sector).to_numpy(float))
            h.append(mandate["max_sector"])
    beta = universe["vendor_beta"].to_numpy(float)
    if "beta_floor" in groups and "beta" in mandate:
        G.append(-beta)
        h.append(-mandate["beta"][0])
    if "beta_ceiling" in groups and "beta" in mandate:
        G.append(beta)
        h.append(mandate["beta"][1])
    for code in sorted(mandate.get("max_currency", {})):
        if f"max_currency:{code}" in groups:
            G.append((universe["currency"] == code).to_numpy(float))
            h.append(mandate["max_currency"][code])
    result = linprog(np.zeros(n), A_ub=np.asarray(G) if G else None, b_ub=np.asarray(h) if G else None,
                     A_eq=np.asarray(Aeq) if Aeq else None, b_eq=np.asarray(beq) if beq else None,
                     bounds=bounds, method="highs")
    return result.status != 2


def all_groups(mandate):
    groups = ["budget", "long_only"]
    for name in ("max_position", "exclude", "max_sector"):
        if name in mandate and mandate[name]:
            groups.append(name)
    if "beta" in mandate:
        groups += ["beta_floor", "beta_ceiling"]
    groups += [f"max_currency:{code}" for code in sorted(mandate.get("max_currency", {}))]
    return groups


@check("The flattened matrices preserve labels and exact rule order", concept="opt.mandate_constraints",
       feedback="Budget belongs in A_eq. Add sector rows alphabetically, then beta floor, beta ceiling and currency caps; keep the universe's ticker order in every column.")
def shape(s):
    got = s.call("build_constraints", U, M)
    for key in ("A_eq", "b_eq", "A_ub", "b_ub"):
        expect.true(isinstance(got[key], np.ndarray), f"build_constraints(...)[{key!r}] must be a NumPy array.")
    expect.equal(got["tickers"], list(U.index), what="build_constraints(...)['tickers']")
    want_names = [f"max_sector:{sector}" for sector in sorted(set(U["sector"]))]
    want_names += ["beta_floor", "beta_ceiling", "max_currency:EUR", "max_currency:GBP", "max_currency:USD"]
    expect.equal(got["names"], want_names, what="build_constraints(...)['names']")
    expect.true(got["A_eq"].shape == (1, len(U)) and got["A_ub"].shape == (len(want_names), len(U)),
                f"The Ashcombe matrices have the wrong shape: {got['A_eq'].shape}, {got['A_ub'].shape}.")


@check("Bounds and each row translate the mandate literally", category="numerical", concept="opt.linear_constraints",
       feedback="A beta-floor row uses minus beta; a sector or currency row selects membership. Exclusions are zero upper bounds, not omitted holdings.")
def rows(s):
    got = s.call("build_constraints", U, M)
    for i, ticker in enumerate(U.index):
        lower, upper = got["bounds"][i]
        expect.close(lower, 0.0, kind="closed_form", what=f"{ticker} lower bound")
        want = 0.0 if ticker in M["exclude"] else M["max_position"]
        expect.close(upper, want, kind="closed_form", what=f"{ticker} upper bound")
    expect.seq_close(got["A_eq"][0], np.ones(len(U)), tol=TOL, what="the budget row")
    beta = U["vendor_beta"].to_numpy(float)
    floor = got["names"].index("beta_floor")
    ceiling = got["names"].index("beta_ceiling")
    expect.seq_close(got["A_ub"][floor], -beta, tol=TOL, what="the beta-floor row")
    expect.close(got["b_ub"][floor], -M["beta"][0], kind="closed_form", what="the beta-floor limit")
    expect.seq_close(got["A_ub"][ceiling], beta, tol=TOL, what="the beta-ceiling row")


@check("The feasible Ashcombe mandate is recognised", concept="opt.infeasibility",
       feedback="Run the zero-objective LP on the flattened matrices. A feasible status means only that at least one portfolio meets the written rules.")
def feasible(s):
    got = s.call("diagnose_mandate", U, M)
    expect.equal(got["status"], "feasible", what="diagnose_mandate(Ashcombe)['status']")
    expect.equal(got["conflict"], [], what="the feasible conflict list")
    expect.true(isinstance(got["relaxations"], pd.DataFrame) and got["relaxations"].empty,
                "A feasible mandate has an empty relaxations DataFrame.")


@check("The reported conflict is irreducible", category="edge", concept="opt.infeasibility",
       feedback="A conflict is a set that is infeasible as a whole and feasible if any one of its named groups is removed. Test the groups, not a solver message.")
def conflict(s):
    got = s.call("diagnose_mandate", U, I)
    expect.equal(got["status"], "infeasible", what="diagnose_mandate(impossible)['status']")
    groups = got["conflict"]
    expect.true(groups and set(groups) <= set(all_groups(I)), f"The conflict names unknown groups: {groups}.")
    expect.true(not active_model(U, I, groups), f"The reported conflict {groups} is actually feasible.")
    for removed in groups:
        expect.true(active_model(U, I, [x for x in groups if x != removed]),
                    f"The set without {removed} is still infeasible, so the conflict is not irreducible.")


@check("The least position-cap relaxation is correct", category="numerical", concept="opt.bounds_constraints",
       feedback="Hold every other rule fixed and bisect the position cap between its current value and 1. The required cap is the boundary that turns status 2 into a feasible LP.")
def relaxation(s):
    got = s.call("diagnose_mandate", U, I)
    table = got["relaxations"]
    expect.true(isinstance(table, pd.DataFrame) and list(table.columns) == ["rule", "current", "required", "increase"],
                f"relaxations has the wrong table shape: {short(table)}.")
    row = table[table["rule"] == "max_position"]
    expect.true(len(row) == 1, "An impossible max_position mandate needs one max_position relaxation row.")
    required = float(row.iloc[0]["required"])
    mandate = dict(I)
    mandate["max_position"] = required - 1e-5
    expect.true(not active_model(U, mandate, all_groups(mandate)), "A cap just below required is already feasible.")
    mandate["max_position"] = required + 1e-5
    expect.true(active_model(U, mandate, all_groups(mandate)), "A cap just above required is still infeasible.")


@check("Missing rules mean absence, not zero", category="edge", concept="opt.mandate_constraints",
       feedback="Only rows named by the mandate exist. The always-present rules are the budget and long-only.")
def optional(s):
    got = s.call("build_constraints", U, {"base_currency": "USD"})
    expect.true(got["A_eq"].shape == (1, len(U)) and got["A_ub"].shape == (0, len(U)),
                "A mandate with no optional keys should contain only the budget equality.")
    expect.true(all(lower == 0 and upper is None for lower, upper in got["bounds"]), "Without optional caps, bounds are [0, infinity).")


@check("No universe or mandate is changed", category="quality", concept="se.assertions",
       feedback="Work on copies or read only. A constraint builder must not sort the caller's universe in place or edit the JSON-like mandate.")
def no_mutation(s):
    s.expect_no_mutation("build_constraints", U.copy(), dict(M))
    s.expect_no_mutation("diagnose_mandate", U.copy(), dict(I))


@check("Hidden check: a different currency-sector conflict", hidden=True, category="edge", concept="opt.linear_constraints",
       feedback="A hidden universe can make a currency cap conflict with a sector or position cap. Rebuild rows from the labels supplied; do not rely on the Ashcombe ticker list.")
def hidden_currency(s):
    u = pd.DataFrame(
        {"sector": ["A", "A", "B", "B"], "currency": ["USD", "USD", "EUR", "EUR"], "vendor_beta": [.8, 1.0, 1.2, 1.1]},
        index=pd.Index(["X", "Y", "Z", "W"], name="ticker"),
    )
    m = {"max_position": .30, "max_sector": .45, "max_currency": {"EUR": .20, "USD": .75}}
    got = s.call("diagnose_mandate", u, m)
    expect.equal(got["status"], "infeasible", what="hidden currency conflict status")
    groups = got["conflict"]
    expect.true(any(x.startswith("max_currency:") for x in groups), f"The conflict should expose a currency group: {groups}.")


@check("Hidden check: invalid reversed exposure bounds fail clearly", hidden=True, category="edge", concept="opt.infeasibility",
       feedback="Validate the exposure range before giving it to the optimiser: a beta floor above its ceiling is invalid data, not an infeasible investment choice.")
def hidden_invalid(s):
    err = expect.raises(ValueError, s.fn("build_constraints"), U.copy(), {"beta": [1.2, .8]},
                        what="build_constraints(a reversed beta range)")
    expect.true(str(err).lower().startswith("invalid"), f"The invalid-range message begins with 'invalid': {err}.")


@check("A diagnosis runs well inside five seconds", category="efficiency", concept="ds.benchmarking",
       feedback="The design should use linear programming on the small group model, not a numerical portfolio search or repeated solver sweeps.")
def performance(s):
    seconds = s.seconds("diagnose_mandate", U, I)
    expect.true(seconds < 5.0, f"diagnose_mandate took {seconds:.3f} seconds; one mandate must finish in under five seconds.")
