import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv").set_index("ticker")
RAND = _sec[_sec["currency"] == "ZAR"].sort_index()
KLOOF = {"max_position": 0.15, "exclude": ["AVP", "CDG"], "max_sector": 0.25, "beta": (0.95, 1.05)}


def reference_rows(universe, mandate):
    """Independent statement of the firm's translation: label -> (row as dict by ticker, right-hand side)."""
    out = {}
    if "max_sector" in mandate:
        for sector in sorted(set(universe["sector"])):
            out[f"sector:{sector}"] = ({t: float(universe.loc[t, "sector"] == sector) for t in universe.index}, mandate["max_sector"])
    if "beta" in mandate:
        out["beta_floor"] = ({t: -float(universe.loc[t, "beta"]) for t in universe.index}, -mandate["beta"][0])
        out["beta_ceiling"] = ({t: float(universe.loc[t, "beta"]) for t in universe.index}, mandate["beta"][1])
    return out


def reference_lp(universe, mandate, c):
    n = len(universe)
    cap = mandate.get("max_position", 1.0)
    ub = [0.0 if t in mandate.get("exclude", []) else cap for t in universe.index]
    rows = reference_rows(universe, mandate)
    A = np.array([[r[0][t] for t in universe.index] for r in rows.values()]) if rows else None
    b = np.array([r[1] for r in rows.values()]) if rows else None
    return linprog(c, A_ub=A, b_ub=b, A_eq=np.ones((1, n)), b_eq=[1.0], bounds=[(0.0, u) for u in ub], method="highs")


def translated(s, universe, mandate, label):
    got = s.call("mandate_constraints", universe, mandate)
    keys = {"bounds", "A_eq", "b_eq", "A_ub", "b_ub"}
    expect.true(isinstance(got, dict) and keys <= set(got),
                f"`mandate_constraints({label})` should return a dict with {sorted(keys)}; it returned {short(got)}.")
    return got


def compare(s, universe, mandate, label):
    got = translated(s, universe, mandate, label)
    cap = mandate.get("max_position", 1.0)
    bounds = [(0.0, 0.0) if t in mandate.get("exclude", []) else (0.0, cap) for t in universe.index]
    expect.true(len(got["bounds"]) == len(bounds) and all(abs(a[0] - b[0]) < 1e-12 and abs(a[1] - b[1]) < 1e-12
                                                           for a, b in zip(got["bounds"], bounds)),
                f"`mandate_constraints({label})['bounds']` should be {bounds}; it is {short(got['bounds'])}.")
    A_eq, b_eq = got["A_eq"], got["b_eq"]
    expect.true(isinstance(A_eq, pd.DataFrame) and list(A_eq.index) == ["budget"] and list(A_eq.columns) == list(universe.index)
                and np.allclose(A_eq.to_numpy(dtype=float), 1.0) and list(pd.Series(b_eq)) == [1.0],
                f"`mandate_constraints({label})`: A_eq should be one row of ones named 'budget' with a column per ticker, "
                "and b_eq [1.0].")
    A, b = got["A_ub"], pd.Series(got["b_ub"])
    ref = reference_rows(universe, mandate)
    expect.true(isinstance(A, pd.DataFrame) and list(A.index) == list(ref) and list(b.index) == list(ref),
                f"`mandate_constraints({label})['A_ub']` and `['b_ub']` should be indexed {list(ref)}; they are indexed "
                f"{list(getattr(A, 'index', []))} and {list(b.index)}.")
    if ref:
        expect.true(list(A.columns) == list(universe.index), f"`mandate_constraints({label})['A_ub']` should have one column "
                    f"per ticker, in the universe's order.")
    for name, (row, rhs) in ref.items():
        expect.seq_close(A.loc[name].to_numpy(dtype=float), [row[t] for t in universe.index], tol=1e-12,
                         what=f"mandate_constraints({label})['A_ub'].loc['{name}']")
        expect.close(float(b[name]), rhs, tol=1e-12, what=f"mandate_constraints({label})['b_ub']['{name}']")


@check("Kloofwater's mandate, translated", concept="opt.mandate_constraints",
       feedback="Bounds (0, cap) per ticker and (0, 0) for an exclusion; a 'budget' row of ones; one 'sector:<name>' row "
       "per sector in alphabetical order; then 'beta_floor' as -beta'w <= -low and 'beta_ceiling' as beta'w <= high.")
def kloofwater(s):
    compare(s, RAND, KLOOF, "rand_universe, kloofwater")


@check("Partial mandates", category="edge", concept="opt.bounds_constraints",
       feedback="A missing key means no such rule: no position limit gives an upper bound of 1, no sector or beta rule "
       "gives no inequality rows (an empty A_ub and b_ub).")
def partial(s):
    compare(s, RAND, {"exclude": ["KGN"]}, "rand_universe, {'exclude': ['KGN']}")
    compare(s, RAND, {"beta": (0.8, 1.0)}, "rand_universe, {'beta': (0.8, 1.0)}")


@check("A universe in its own order", category="edge", concept="la.matrix_multiplication",
       feedback="Columns and bounds follow the universe's index as given; only the sector rows are sorted by name.")
def own_order(s):
    universe = _sec.loc[["WRW", "ABE", "GRB", "BWS", "CGP", "THB"]]
    compare(s, universe, {"max_position": 0.3, "max_sector": 0.4, "beta": (0.7, 1.1)}, "six shares in a given order, ...")


@check("Feasibility by linear programme", concept="opt.linear_constraints",
       feedback="Test whether any portfolio meets every rule with linprog and a zero objective: status 0 is feasible, 2 is "
       "not. Kloofwater as written is infeasible; with the floor at 0.92 it is not.")
def feasibility(s):
    expect.equal(bool(s.call("is_feasible", RAND, KLOOF)), False, what="is_feasible(rand_universe, kloofwater)")
    eased = dict(KLOOF, beta=(0.92, 1.05))
    expect.equal(bool(s.call("is_feasible", RAND, eased)), True, what="is_feasible(rand_universe, floor 0.92)")
    expect.equal(bool(s.call("is_feasible", RAND, {"max_position": 0.08})), False,
                 what="is_feasible(rand_universe, {'max_position': 0.08})")


@check("The range of beta the other rules allow", concept="port.factor_models",
       feedback="Two linear programmes over the same constraints: minimise exposure'w, and minimise -exposure'w for the "
       "maximum.")
def beta_range(s):
    mandate = {k: v for k, v in KLOOF.items() if k != "beta"}
    got = s.call("attainable_range", RAND, mandate, RAND["beta"])
    x = RAND["beta"].to_numpy()
    low, high = reference_lp(RAND, mandate, x).fun, -reference_lp(RAND, mandate, -x).fun
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`attainable_range(...)` should return a tuple (low, high); it returned {short(got)}.")
    expect.close(got[0], low, tol=1e-9, what="attainable_range(rand_universe, mandate without the band, beta)[0]")
    expect.close(got[1], high, tol=1e-9, what="attainable_range(rand_universe, mandate without the band, beta)[1]")


@check("Any exposure, matched by ticker", category="edge", concept="opt.linear_constraints",
       feedback="Reindex the exposure to the universe's tickers before building the objective; it may come in another order.")
def other_exposure(s):
    exposure = pd.Series(np.linspace(0.01, 0.06, len(RAND)), index=RAND.index[::-1])
    mandate = {"max_position": 0.2, "max_sector": 0.3}
    got = s.call("attainable_range", RAND, mandate, exposure)
    x = exposure.reindex(RAND.index).to_numpy()
    expect.close(got[0], reference_lp(RAND, mandate, x).fun, tol=1e-9, what="attainable_range(..., a yield)[0]")
    expect.close(got[1], -reference_lp(RAND, mandate, -x).fun, tol=1e-9, what="attainable_range(..., a yield)[1]")


@check("No portfolio, no range", category="edge", concept="opt.linear_constraints",
       feedback="When the mandate allows no portfolio, there is no lowest or highest exposure: raise ValueError rather than "
       "return the solver's placeholder values.")
def empty(s):
    expect.raises(ValueError, s.fn("attainable_range"), RAND, KLOOF, RAND["beta"], what="attainable_range(rand_universe, kloofwater, beta)")


@check("Inputs are left unchanged", category="quality", concept="opt.mandate_constraints",
       feedback="Build new arrays; never add columns to the universe or change the mandate dict.")
def no_mutation(s):
    s.expect_no_mutation("mandate_constraints", RAND.copy(), {k: (list(v) if isinstance(v, list) else v) for k, v in KLOOF.items()})
