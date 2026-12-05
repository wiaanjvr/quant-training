import itertools
import math

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MU = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(FUNDS)
_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
COV = _nav[FUNDS].pct_change().iloc[1:].cov() * 252
FIELDS = {"expected_return": "number", "ceiling_binds": "bool", "risk_aversion": "number", "return_per_point": "number",
          "least_volatility": "number", "advice": "text"}


def box(S, m, cap, delta=None):
    """Active-set enumeration over {0, free, cap}: minimum variance (delta None) or the utility optimum."""
    n, best = len(S), None
    for state in itertools.product((0, 1, 2), repeat=n):
        free = [i for i in range(n) if state[i] == 1]
        w = np.array([cap if state[i] == 2 else 0.0 for i in range(n)])
        if free:
            k = len(free)
            H = (2.0 if delta is None else delta) * S[np.ix_(free, free)]
            lin = (2.0 if delta is None else delta) * S[np.ix_(free, range(n))] @ w - (0 if delta is None else m[free])
            K = np.block([[H, np.ones((k, 1))], [np.ones((1, k)), np.zeros((1, 1))]])
            try:
                w[free] = np.linalg.solve(K, np.r_[-lin, 1 - w.sum()])[:k]
            except np.linalg.LinAlgError:
                continue
        if w.min() < -1e-10 or w.max() > cap + 1e-10 or abs(w.sum() - 1) > 1e-9:
            continue
        obj = w @ S @ w if delta is None else -(m @ w - delta / 2 * w @ S @ w)
        if best is None or obj < best[0]:
            best = (obj, w)
    return best[1] if best else None


def reference(mu, cov, max_vol, cap):
    """(weights, delta) by bisection on delta over enumerated utility optima; None if infeasible."""
    S, m = cov.loc[mu.index, mu.index].to_numpy(), mu.to_numpy()
    n = len(m)
    calm = box(S, m, cap)
    if calm is None or math.sqrt(calm @ S @ calm) > max_vol + 1e-12:
        return None
    top = linprog(-m, A_eq=np.ones((1, n)), b_eq=[1.0], bounds=[(0, cap)] * n, method="highs").x
    if math.sqrt(top @ S @ top) <= max_vol:
        return top, 0.0
    lo, hi = 1e-6, 1e6
    for _ in range(90):
        mid = math.sqrt(lo * hi)
        w = box(S, m, cap, mid)
        lo, hi = (mid, hi) if math.sqrt(w @ S @ w) > max_vol else (lo, mid)
    return box(S, m, cap, hi), hi


def random_problem(n, seed):
    rng = np.random.default_rng(seed)
    names = [f"A{i}" for i in range(n)]
    x = rng.normal(0, 0.01, (500, n)) + rng.normal(0, 0.006, (500, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    return pd.Series(rng.uniform(0.02, 0.10, n), index=names), cov


def judged(s, mu, cov, max_vol, cap, label):
    got = s.call("max_return_portfolio", mu, cov, max_vol, cap)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(mu.index),
                f"`max_return_portfolio({label})` should be a Series indexed {list(mu.index)}; it returned {short(got)}.")
    w = got.to_numpy(dtype=float)
    S, m = cov.loc[mu.index, mu.index].to_numpy(), mu.to_numpy()
    ref = reference(mu, cov, max_vol, cap)[0]
    vol = math.sqrt(max(w @ S @ w, 0.0))
    expect.true(w.min() >= -1e-6 and w.max() <= cap + 1e-6 and abs(w.sum() - 1) <= 1e-6 and vol <= max_vol + 1e-6,
                f"`max_return_portfolio({label})` gives {np.round(w, 6).tolist()} with volatility {vol:.7f}: it breaks a "
                "constraint (fully invested, long-only, capped, volatility at most the ceiling).")
    expect.true(w @ m >= ref @ m * (1 - 1e-5),
                f"`max_return_portfolio({label})` expects {w @ m:.7f}, but an allowed portfolio expects {ref @ m:.7f}. "
                "The solver stopped short of the best.")
    return w


@check("The Haddads' portfolio", concept="opt.mvo_formulation",
       feedback="Maximise expected return with variance at most the ceiling squared, fully invested, long-only, no fund "
       "above the cap. Check the answer against the constraints, not the solver's status.")
def haddad(s):
    judged(s, MU, COV, 0.08, 0.6, "mu, cov, 0.08, cap=0.6")


@check("Ceilings across the range, with a cap that binds", concept="opt.quadratic_programming",
       feedback="At high ceilings the cap binds and other funds fill in; at low ones the calmest assets dominate. The same "
       "formulation must hold for every ceiling and any number of assets.")
def random_range(s):
    mu, cov = random_problem(5, 20261210)
    S = cov.to_numpy()
    calm = math.sqrt(box(S, mu.to_numpy(), 0.35) @ S @ box(S, mu.to_numpy(), 0.35))
    for v in (calm * 1.02, calm * 1.4, calm * 2.0):
        judged(s, mu, cov, round(v, 6), 0.35, f"a five-asset problem, {round(v, 6)}, cap=0.35")


@check("A ceiling that does not bind", category="edge", concept="opt.mvo_formulation",
       feedback="When the most rewarding allowed portfolio is already calmer than the ceiling, the answer is that "
       "portfolio: the ceiling is slack, not an equality to hit.")
def slack(s):
    judged(s, MU, COV, 0.30, 0.6, "mu, cov, 0.30, cap=0.6")


@check("A ceiling no allowed portfolio meets", category="edge", concept="opt.quadratic_programming",
       feedback="With every fund at most the cap, volatility cannot go below the least-variance allowed portfolio's. A "
       "lower ceiling has no answer: raise ValueError beginning \"infeasible\" rather than return the nearest portfolio.")
def infeasible(s):
    err = expect.raises(ValueError, s.fn("max_return_portfolio"), MU, COV, 0.04, 0.6, what="max_return_portfolio(mu, cov, 0.04, cap=0.6)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")


@check("Assets matched by name", category="edge", concept="port.mean_variance",
       feedback="Reorder cov to mu's labels before building the problem; return weights indexed like mu.")
def order(s):
    shuffled = COV.loc[["SGBE", "KGLD", "HAEF", "MWEI"], ["SGBE", "KGLD", "HAEF", "MWEI"]]
    judged(s, MU, shuffled, 0.08, 0.6, "mu, cov_in_another_order, 0.08, cap=0.6")


@check("FINDINGS: the Haddads' portfolio and its price", concept="opt.risk_aversion",
       feedback="The expected return is the weights times mu. The risk aversion is twice the ceiling's multiplier; on the "
       "free funds mu_i - delta (Sigma w)_i is equal. The return per point is delta x 0.08 x 0.01. The least volatility is "
       "the minimum-variance allowed portfolio's.")
def findings(s):
    found = s.findings(FIELDS)
    w, delta = reference(MU, COV, 0.08, 0.6)
    S, m = COV.to_numpy(), MU.to_numpy()
    calm = box(S, m, 0.6)
    expect.close(found["expected_return"], w @ m, rel=1e-5, what='FINDINGS["expected_return"]')
    expect.true(found["ceiling_binds"] is True or found["ceiling_binds"] == True,  # noqa: E712
                'FINDINGS["ceiling_binds"]: is the most rewarding allowed portfolio calmer than 8%?')
    expect.close(found["risk_aversion"], delta, rel=1e-3, what='FINDINGS["risk_aversion"]')
    expect.close(found["return_per_point"], delta * 0.08 * 0.01, rel=1e-2, what='FINDINGS["return_per_point"]')
    expect.close(found["least_volatility"], math.sqrt(calm @ S @ calm), rel=1e-5, what='FINDINGS["least_volatility"]')


@check("Inputs are left unchanged", category="quality", concept="opt.quadratic_programming",
       feedback="Build the problem from aligned copies; never write into mu or cov.")
def no_mutation(s):
    s.expect_no_mutation("max_return_portfolio", MU.copy(), COV.copy(), 0.08, 0.6)
