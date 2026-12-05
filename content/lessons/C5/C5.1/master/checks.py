import math

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MU = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(FUNDS)
_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
COV = _nav[FUNDS].pct_change().iloc[1:].cov() * 252
RF = 0.03303
MODELS = {"cautious": {"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "income": {"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05},
          "balanced": {"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}, "growth": {"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05},
          "flagship": {"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}}
FIELDS = {"cautious_cash": "number", "balanced_gap": "number", "growth_gap": "number", "growth_allowed": "bool",
          "flagship_risk_aversion": "number", "advice": "text"}


def box_qp(P, q, upper, x):
    """Primal active-set method (Nocedal and Wright 16.3) for min 1/2 x'Px + q'x s.t. sum(x) = 1, 0 <= x <= upper,
    started from the feasible point x. Exact up to rounding."""
    n = len(q)
    G = np.vstack([-np.eye(n), np.eye(n)])
    h = np.r_[np.zeros(n), upper]
    x = x.copy()
    W = [i for i in range(2 * n) if G[i] @ x >= h[i] - 1e-12][: n - 1]
    for _ in range(200):
        C = np.vstack([np.ones((1, n))] + ([G[W]] if W else []))
        m = len(C)
        K = np.block([[P, C.T], [C, np.zeros((m, m))]])
        sol = np.linalg.lstsq(K, np.r_[-(P @ x + q), np.zeros(m)], rcond=None)[0]
        p, lam = sol[:n], sol[n + 1:]
        if np.linalg.norm(p) < 1e-13:
            if not W or lam.min() >= -1e-13:
                return x
            W.pop(int(np.argmin(lam)))
            continue
        alpha, block = 1.0, None
        for i in range(2 * n):
            if i not in W and G[i] @ p > 1e-15:
                t = (h[i] - G[i] @ x) / (G[i] @ p)
                if t < alpha:
                    alpha, block = max(t, 0.0), i
        x = x + alpha * p
        if block is not None:
            W.append(block)
    raise RuntimeError("reference solver did not converge")


def reference(mu_all, S_all, upper, vol):
    """(weights, delta) for the most return with volatility at most vol: bisection on delta over utility QPs."""
    n = len(mu_all)
    top = linprog(-mu_all, A_eq=np.ones((1, n)), b_eq=[1.0], bounds=list(zip(np.zeros(n), upper)), method="highs").x
    if math.sqrt(max(top @ S_all @ top, 0)) <= vol:
        return top, 0.0
    x = top
    lo, hi = 1e-4, 1e5
    for _ in range(64):
        mid = math.sqrt(lo * hi)
        x = box_qp(mid * S_all, -mu_all, upper, x)
        lo, hi = (mid, hi) if math.sqrt(max(x @ S_all @ x, 0)) > vol else (lo, mid)
    return box_qp(hi * S_all, -mu_all, upper, x), hi


def with_cash(mu, cov, rf, cap):
    n = len(mu)
    S = np.zeros((n + 1, n + 1))
    S[:n, :n] = cov.loc[mu.index, mu.index].to_numpy()
    return np.r_[mu.to_numpy(), rf], S, np.r_[np.full(n, cap), 1.0]


def random_problem(n, seed):
    rng = np.random.default_rng(seed)
    names = [f"R{i}" for i in range(n)]
    x = rng.normal(0, 0.012, (500, n)) + rng.normal(0, 0.006, (500, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    return pd.Series(rng.uniform(0.03, 0.10, n), index=names), cov


def table(s, mu, cov, rf, vols, cap, label):
    got = s.call("efficient_table", mu, cov, rf, vols, cap)
    columns = list(mu.index) + ["CASH", "expected_return", "risk_aversion"]
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == columns and len(got) == len(vols),
                f"`efficient_table({label})` should be a DataFrame with one row per ceiling and the columns {columns}; "
                f"it returned {short(got)}.")
    expect.true(np.allclose(np.asarray(got.index, float), vols, rtol=0, atol=1e-12),
                f"`efficient_table({label})` should be indexed by the ceilings in the order given: {vols}.")
    return got


def verify(got, mu, cov, rf, vols, cap, label, check_delta=True):
    m, S, upper = with_cash(mu, cov, rf, cap)
    for k, vol in enumerate(vols):
        row = got.iloc[k]
        w = row[list(mu.index) + ["CASH"]].to_numpy(dtype=float)
        v = math.sqrt(max(w @ S @ w, 0.0))
        expect.true(w.min() >= -1e-6 and np.all(w <= upper + 1e-6) and abs(w.sum() - 1) <= 1e-6 and v <= vol + 1e-6,
                    f"`efficient_table({label})`, ceiling {vol}: the row {np.round(w, 6).tolist()} (volatility {v:.7f}) "
                    "breaks a constraint.")
        ref, delta = reference(m, S, upper, vol)
        expect.true(w @ m >= ref @ m * (1 - 1e-5), f"`efficient_table({label})`, ceiling {vol}: expected return "
                    f"{w @ m:.7f}, but an allowed portfolio reaches {ref @ m:.7f}.")
        expect.close(float(row["expected_return"]), float(w @ m), tol=1e-9,
                     what=f"efficient_table({label}).loc[{vol}, 'expected_return']")
        if check_delta:
            expect.close(float(row["risk_aversion"]), delta, rel=1e-3, tol=1e-6,
                         what=f"efficient_table({label}).loc[{vol}, 'risk_aversion']")


def model_vols():
    S = COV.to_numpy()
    return [float(math.sqrt(w @ S @ w)) for w in (pd.Series(v).reindex(FUNDS).fillna(0.0).to_numpy() for v in MODELS.values())]


@check("The funds at the five models' volatilities", concept="opt.mvo_formulation",
       feedback="Add cash as an asset with return rf and a zero row and column; for each ceiling maximise expected return "
       "with variance at most the ceiling squared, fully invested, funds between 0 and the cap, cash between 0 and 1. "
       "The risk aversion is twice the ceiling's multiplier.")
def funds(s):
    vols = model_vols()
    verify(table(s, MU, COV, RF, vols, 0.6, "mu, cov, rf, model volatilities, cap=0.6"), MU, COV, RF, vols, 0.6,
           "mu, cov, rf, model volatilities, cap=0.6")


@check("FINDINGS: the models against their efficient rows", concept="opt.risk_aversion",
       feedback="Each figure comes from the row at that model's own volatility: cash weight, the row's expected return "
       "less the model's (weights times mu), and the row's risk aversion. A model that holds more than 60% in a fund "
       "does not meet the mandate.")
def findings(s):
    found = s.findings(FIELDS)
    m, S, upper = with_cash(MU, COV, RF, 0.6)
    vols = dict(zip(MODELS, model_vols()))
    own = {k: pd.Series(v).reindex(FUNDS).fillna(0.0).to_numpy() @ MU.to_numpy() for k, v in MODELS.items()}
    cautious = reference(m, S, upper, vols["cautious"])[0]
    expect.close(found["cautious_cash"], cautious[-1], tol=1e-4, what='FINDINGS["cautious_cash"]')
    for name in ("balanced", "growth"):
        ref = reference(m, S, upper, vols[name])[0]
        expect.close(found[f"{name}_gap"], ref @ m - own[name], tol=2e-6, what=f'FINDINGS["{name}_gap"]')
    expect.true(found["growth_allowed"] is False or found["growth_allowed"] == False,  # noqa: E712
                'FINDINGS["growth_allowed"]: compare the growth model\'s weights with the 60% cap.')
    expect.close(found["flagship_risk_aversion"], reference(m, S, upper, vols["flagship"])[1], rel=1e-3,
                 what='FINDINGS["flagship_risk_aversion"]')


@check("Inputs are left unchanged", category="quality", concept="opt.quadratic_programming",
       feedback="Build the enlarged problem from copies; never add cash to the caller's mu or cov.")
def no_mutation(s):
    s.expect_no_mutation("efficient_table", MU.copy(), COV.copy(), RF, [0.06], 0.6)


@check("Hidden check", hidden=True, category="numerical", concept="opt.quadratic_programming",
       feedback="A hidden problem with six assets, a tight cap and low ceilings, where much of the portfolio is in cash. "
       "Some rows were not the best allowed portfolio, broke a constraint or carried the wrong risk aversion: with cash, "
       "the covariance matrix is singular, so rely on a solver and verify its answer.")
def low_ceilings(s):
    mu, cov = random_problem(6, 20261220)
    vols = [0.01, 0.03, 0.06]
    verify(table(s, mu, cov, 0.03, vols, 0.3, "hidden problem"), mu, cov, 0.03, vols, 0.3, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="opt.risk_aversion",
       feedback="A hidden problem includes a ceiling above the volatility of the most rewarding allowed portfolio. There "
       "the ceiling is slack: the row is that portfolio and its risk aversion is zero, not a number from a solver's "
       "inactive multiplier.")
def slack_rows(s):
    mu, cov = random_problem(4, 20261221)
    vols = [0.9, 0.05]
    verify(table(s, mu, cov, 0.025, vols, 0.5, "hidden problem"), mu, cov, 0.025, vols, 0.5, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="opt.mvo_formulation",
       feedback="A hidden problem passes the covariance in a different order from mu and the ceilings out of order. Match "
       "assets by name and keep the rows in the order of the ceilings given.")
def order(s):
    mu, cov = random_problem(5, 20261222)
    cov = cov.loc[cov.index[::-1], cov.index[::-1]]
    vols = [0.12, 0.02, 0.07]
    verify(table(s, mu, cov, 0.035, vols, 1.0, "hidden problem"), mu, cov, 0.035, vols, 1.0, "hidden problem")
