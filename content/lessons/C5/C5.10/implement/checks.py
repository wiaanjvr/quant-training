import itertools

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

ASSETS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MU = pd.Series([0.082, 0.072, 0.0385, 0.023], index=ASSETS)
VOL = np.array([0.18, 0.16, 0.07, 0.10])
CORR = np.array([[1.0, 0.82, 0.20, 0.05],
                 [0.82, 1.0, 0.15, 0.03],
                 [0.20, 0.15, 1.0, -0.15],
                 [0.05, 0.03, -0.15, 1.0]])
COV = pd.DataFrame(np.outer(VOL, VOL) * CORR, index=ASSETS, columns=ASSETS)
FEAS, OPT = 2e-4, 1e-4


def exact_frontier(mu, cov, delta, cap):
    """Independent small-QP reference: enumerate every lower/free/upper active set."""
    names = list(mu.index)
    m = mu.to_numpy(float)
    S = cov.loc[names, names].to_numpy(float)
    n = len(names)
    if delta <= 0:
        result = linprog(-m, A_eq=np.ones((1, n)), b_eq=[1.0], bounds=[(0, cap)] * n, method="highs")
        if result.status != 0:
            raise ValueError("infeasible")
        w = result.x
        return w, float(m @ w - delta / 2 * w @ S @ w)
    best = None
    for state in itertools.product((0, 1, 2), repeat=n):
        fixed = np.array([cap if x == 2 else 0.0 for x in state])
        free = np.flatnonzero(np.asarray(state) == 1)
        remaining = 1.0 - fixed.sum()
        if len(free) == 0:
            if abs(remaining) > 1e-10:
                continue
            w = fixed
        else:
            P = delta * S[np.ix_(free, free)]
            q = -m[free] + delta * S[np.ix_(free, np.arange(n))] @ fixed
            K = np.block([[P, np.ones((len(free), 1))],
                          [np.ones((1, len(free))), np.zeros((1, 1))]])
            try:
                solved = np.linalg.solve(K, np.r_[-q, remaining])
            except np.linalg.LinAlgError:
                continue
            w = fixed.copy()
            w[free] = solved[:-1]
        if w.min() < -1e-10 or w.max() > cap + 1e-10 or abs(w.sum() - 1) > 1e-8:
            continue
        score = float(m @ w - delta / 2 * w @ S @ w)
        if best is None or score > best[1]:
            best = (w, score)
    if best is None:
        raise ValueError("infeasible")
    return best


def judged(s, mu=MU, cov=COV, deltas=(2.0, 4.0, 8.0), cap=0.55, label="four funds"):
    got = s.call("pareto_front", mu, cov, list(deltas), cap)
    columns = ["risk_aversion", *list(mu.index), "expected_return", "variance", "pareto"]
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == columns,
                f"`pareto_front({label})` should return columns {columns}; it returned {short(got)}.")
    expect.seq_close(list(got["risk_aversion"]), list(deltas), tol=0, what="risk_aversion rows")
    for row, delta in zip(got.to_dict("records"), deltas):
        w = np.array([row[name] for name in mu.index], dtype=float)
        expect.true(w.min() >= -FEAS and w.max() <= cap + FEAS and abs(w.sum() - 1) <= FEAS,
                    f"`pareto_front({label}, delta={delta:g})` breaks the mandate: sum {w.sum():.8f}, "
                    f"range {w.min():.8f} to {w.max():.8f}.")
        _, best = exact_frontier(mu, cov, delta, cap)
        S = cov.loc[mu.index, mu.index].to_numpy(float)
        mine = float(mu.to_numpy() @ w - delta / 2 * w @ S @ w)
        expect.true(mine >= best - OPT,
                    f"`pareto_front({label}, delta={delta:g})` has utility {mine:.8f}, below the exact optimum "
                    f"{best:.8f}.")
        expect.close(row["expected_return"], float(mu.to_numpy() @ w), tol=1e-10, what="expected_return")
        expect.close(row["variance"], float(w @ S @ w), tol=1e-10, what="variance")
    return got


@check("The family's four-fund front", concept="opt.scalarisation",
       feedback="For each supplied delta solve mu'w - delta/2 w'Sw with the same long-only, fully invested position cap, "
       "and keep the rows in the delta order. The covariance is aligned by asset label.")
def family_front(s):
    judged(s)


@check("The delta-2 and delta-8 reference points", category="numerical", concept="opt.risk_aversion",
       feedback="At delta 2 the solution has about 7.06% expected return and 13.63% volatility; at delta 8 it gives more "
       "weight to the lower-risk assets, around 4.57% return and 6.40% volatility.")
def reference_points(s):
    got = judged(s)
    expect.close(got.loc[0, "expected_return"], 0.0705669562, rel=1e-6, what="delta 2 expected return")
    expect.close(got.loc[0, "variance"], 0.0185794428, rel=1e-6, what="delta 2 variance")
    expect.close(got.loc[2, "expected_return"], 0.0456636927, rel=1e-6, what="delta 8 expected return")
    expect.close(got.loc[2, "variance"], 0.0040919043, rel=1e-6, what="delta 8 variance")


@check("Pareto flags compare all pairs", concept="opt.pareto",
       feedback="One row dominates another only when its expected return is at least as large, its variance no larger, "
       "and at least one is strictly better. Check every pair, not just adjacent rows.")
def dominance(s):
    got = judged(s)
    for i, row in got.iterrows():
        dominated = any(j != i
                        and got.loc[j, "expected_return"] >= row["expected_return"]
                        and got.loc[j, "variance"] <= row["variance"]
                        and (got.loc[j, "expected_return"] > row["expected_return"]
                             or got.loc[j, "variance"] < row["variance"])
                        for j in got.index)
        expect.equal(bool(row["pareto"]), not dominated, what=f"pareto flag on row {i}")
    expect.true(got["pareto"].all(), "The positive risk-aversion utility points should all be Pareto efficient.")


@check("The frontier is labelled in another asset order", category="edge", concept="port.efficient_frontier",
       feedback="Match every covariance row and column to the expected-return Series by label and return the assets in "
       "the Series' order. Position is not identity.")
def alignment(s):
    order = ["KGLD", "MWEI", "SGBE", "HAEF"]
    judged(s, MU.reindex(order), COV.loc[ASSETS, ASSETS].copy(), (3.0, 7.0), 0.55,
           "assets and covariance in different orders")


@check("A tighter cap still binds correctly", category="numerical", concept="opt.mandate_constraints",
       feedback="A cap of 0.40 is a hard position rule. The best portfolio changes, but the budget and cap still have to "
       "hold and the same delta objective still decides the weights.")
def tighter_cap(s):
    judged(s, deltas=(2.0, 4.0, 8.0), cap=0.40, label="a 40% cap")


@check("An impossible common cap is rejected", category="edge", concept="opt.mandate_constraints",
       feedback="If the number of assets times the cap is below one, even assigning every asset its cap cannot fund the "
       "portfolio. Raise ValueError beginning 'infeasible'.")
def impossible(s):
    expect.raises(ValueError, s.fn("pareto_front"), MU, COV, [2.0], 0.20)


@check("Inputs remain unchanged", category="quality", concept="port.efficient_frontier",
       feedback="Build a labelled result without modifying the caller's expected-return Series or covariance DataFrame.")
def no_mutation(s):
    s.expect_no_mutation("pareto_front", MU.copy(), COV.copy(), [2.0, 6.0], 0.55)


@check("Hidden check", hidden=True, category="numerical", concept="opt.risk_aversion",
       feedback="A hidden risk-aversion grid and a covariance with a different order: each row must be the exact optimum "
       "for its own delta, while the weights and reported figures follow the supplied labels.")
def hidden_grid(s):
    order = ["SGBE", "HAEF", "KGLD", "MWEI"]
    judged(s, MU.reindex(order), COV.loc[list(reversed(ASSETS)), list(reversed(ASSETS))],
           (1.5, 5.0, 12.0, 6.0), 0.60, "hidden grid")


@check("Hidden check", hidden=True, category="edge", concept="opt.mandate_constraints",
       feedback="A hidden three-asset universe with another cap: the same convex programme and Pareto definition apply, "
       "without relying on the four names in the brief.")
def hidden_universe(s):
    names = ["A", "B", "C"]
    mu = pd.Series([0.09, 0.055, 0.025], index=names)
    cov = pd.DataFrame([[0.030, 0.004, -0.002],
                        [0.004, 0.012, 0.001],
                        [-0.002, 0.001, 0.004]], index=names, columns=names)
    judged(s, mu, cov, (2.0, 10.0), 0.60, "hidden three-asset universe")
