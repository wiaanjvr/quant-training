import itertools
import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MU = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(FUNDS)
_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
COV = _nav[FUNDS].pct_change().iloc[1:].cov() * 252
RF = 0.03303
FIELDS = {"mwei_weight": "number", "sharpe": "number", "haef_enters": "number", "mwei_leaves": "number",
          "sharpe_gain": "number", "in_standard_errors": "number", "advice": "text"}


def max_sharpe_enum(m, S, rf, cap=1.0):
    """y-transform, enumerated over zero / free / at-cap assignments (an exact, independent formulation)."""
    n, e, best = len(m), m - rf, None
    for state in itertools.product((0, 1, 2), repeat=n):
        rows, rhs = [e], [1.0]
        for i in range(n):
            if state[i] == 0:
                rows.append(np.eye(n)[i]); rhs.append(0.0)
            elif state[i] == 2:
                rows.append(np.eye(n)[i] - cap); rhs.append(0.0)
        A = np.array(rows)
        k = len(A)
        try:
            y = np.linalg.solve(np.block([[2 * S, A.T], [A, np.zeros((k, k))]]), np.r_[np.zeros(n), rhs])[:n]
        except np.linalg.LinAlgError:
            continue
        total = y.sum()
        if total <= 0 or y.min() < -1e-12 * total or y.max() > cap * total * (1 + 1e-10):
            continue
        if best is None or y @ S @ y < best[0]:
            best = (y @ S @ y, y / total)
    return best[1]


def ratio(w, m, S, rf):
    return (w @ m - rf) / math.sqrt(w @ S @ w)


def break_even(m, S, rf, k, fund, held_before):
    lo, hi = 0.0, 0.05
    for _ in range(45):
        mid = (lo + hi) / 2
        x = m.copy(); x[k] += mid
        lo, hi = (mid, hi) if (max_sharpe_enum(x, S, rf)[fund] > 1e-9) == held_before else (lo, mid)
    return (lo + hi) / 2


S0, M0 = COV.to_numpy(), MU.to_numpy()
BASE = max_sharpe_enum(M0, S0, RF)
ENTERS = break_even(M0, S0, RF, 1, 1, False)
LEAVES = break_even(M0, S0, RF, 1, 0, True)


def random_problem(n, seed):
    rng = np.random.default_rng(seed)
    names = [f"F{i}" for i in range(n)]
    x = rng.normal(0, 0.01, (500, n)) + rng.normal(0, 0.006, (500, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    return pd.Series(rng.uniform(0.03, 0.10, n), index=names), cov


def path_ok(s, mu, cov, rf, asset, shifts, cap, label):
    got = s.call("weight_path", mu, cov, rf, asset, shifts, cap)
    columns = list(mu.index) + ["sharpe"]
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == columns and len(got) == len(shifts),
                f"`weight_path({label})` should be a DataFrame with one row per shift and the columns {columns}; it "
                f"returned {short(got)}.")
    expect.true(np.allclose(np.asarray(got.index, float), shifts, rtol=0, atol=1e-12),
                f"`weight_path({label})` should be indexed by the shifts in the order given.")
    S, k = cov.loc[mu.index, mu.index].to_numpy(), list(mu.index).index(asset)
    for row, shift in enumerate(shifts):
        m = mu.to_numpy().copy(); m[k] += shift
        w = got.iloc[row, :-1].to_numpy(dtype=float)
        expect.true(w.min() >= -1e-6 and w.max() <= cap + 1e-6 and abs(w.sum() - 1) <= 1e-6,
                    f"`weight_path({label})`, shift {shift}: the weights {np.round(w, 6).tolist()} break a constraint.")
        best = ratio(max_sharpe_enum(m, S, rf, cap), m, S, rf)
        mine = ratio(w, m, S, rf)
        expect.true(mine >= best * (1 - 1e-5), f"`weight_path({label})`, shift {shift}: Sharpe ratio {mine:.7f}, but an "
                    f"allowed portfolio reaches {best:.7f} on the shifted assumptions.")
        expect.close(float(got.iloc[row, -1]), mine, rel=1e-7, tol=1e-9, what=f"weight_path({label}).loc[{shift}, 'sharpe']")


@check("HAEF's path", concept="opt.input_sensitivity",
       feedback="For each shift, add it to HAEF's expected return only, re-solve the long-only maximum-Sharpe problem, and "
       "report the weights and their Sharpe ratio on the shifted assumptions.")
def haef_path(s):
    path_ok(s, MU, COV, RF, "HAEF", [0.0, 0.01, 0.014, 0.02], 1.0, "mu, cov, rf, 'HAEF', [0.0, 0.01, 0.014, 0.02]")


@check("Another asset, a cap, shifts in both directions, cov in another order", category="edge", concept="opt.max_sharpe",
       feedback="Shifts may be negative and need not be sorted; with a cap the scaled constraint is y_i <= cap sum(y). "
       "Match cov to mu by label, and keep the rows in the order given.")
def other(s):
    mu, cov = random_problem(5, 20270110)
    cov = cov.loc[cov.index[::-1], cov.index[::-1]]
    path_ok(s, mu, cov, 0.03, "F2", [0.02, -0.01, 0.0], 0.4, "a five-asset problem, 'F2', [0.02, -0.01, 0.0], cap=0.4")


@check("FINDINGS: the committee's portfolio", concept="opt.max_sharpe",
       feedback="On the unshifted assumptions: MWEI's weight in the long-only maximum-Sharpe portfolio, and its ex-ante "
       "Sharpe ratio with rf = 0.03303.")
def findings_base(s):
    found = s.findings(FIELDS)
    expect.close(found["mwei_weight"], BASE[0], tol=1e-4, what='FINDINGS["mwei_weight"]')
    expect.close(found["sharpe"], ratio(BASE, M0, S0, RF), rel=1e-5, what='FINDINGS["sharpe"]')


@check("FINDINGS: the break-evens", concept="opt.input_sensitivity",
       feedback="Bisect on HAEF's shift with a solver accurate enough to tell a weight of 1e-6 from zero: HAEF enters at "
       "the first shift where its weight is above 1e-6; MWEI leaves at the first shift where its weight is not.")
def findings_breaks(s):
    found = s.findings(FIELDS)
    expect.close(found["haef_enters"], ENTERS, tol=1e-5, what='FINDINGS["haef_enters"]')
    expect.close(found["mwei_leaves"], LEAVES, tol=1e-5, what='FINDINGS["mwei_leaves"]')
    expect.close(found["in_standard_errors"], LEAVES / 0.0234, tol=5e-4, what='FINDINGS["in_standard_errors"]')


@check("FINDINGS: how little the swap gains", concept="port.estimation_error",
       feedback="At the rise where MWEI leaves, compare two portfolios on the same raised assumptions: the re-optimised "
       "one and the committee's original weights.")
def findings_gain(s):
    found = s.findings(FIELDS)
    raised = M0.copy(); raised[1] += LEAVES
    gain = ratio(max_sharpe_enum(raised, S0, RF), raised, S0, RF) - ratio(BASE, raised, S0, RF)
    expect.close(found["sharpe_gain"], gain, tol=2e-4, what='FINDINGS["sharpe_gain"]')


@check("Inputs are left unchanged", category="quality", concept="opt.input_sensitivity",
       feedback="Shift a copy of mu for each row; never write the shift into the caller's Series.")
def no_mutation(s):
    s.expect_no_mutation("weight_path", MU.copy(), COV.copy(), RF, "HAEF", [0.01], 1.0)
