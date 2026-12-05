import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short  # noqa: F401

FUNDS = ["MWEI", "SGBE", "KGLD"]
_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_ret = _nav[FUNDS].pct_change().iloc[1:]
_reg = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
_stress = _reg.reindex(_ret.index).isin(["bear", "high_volatility"])
COV = _ret.cov() * 252
STRESS = _ret[_stress].cov() * 252
FIELDS = {"budget_mwei": "number", "erc_equity_stress": "number", "stress_erc_mwei": "number",
          "sixty_forty_stress_vol": "number", "advice": "text"}


def budget_reference(S, b):
    """Risk budgeting by a different route: scipy's root finder on the share equations themselves,
    w_i (S w)_i / (w' S w) = b_i for all but one asset, plus the budget, from budget-scaled inverse volatility."""
    from scipy.optimize import root
    n = len(S)

    def equations(w):
        g = S @ w
        return np.r_[(w * g / (w @ g) - b)[:-1], w.sum() - 1]

    w0 = b / np.sqrt(np.diag(S))
    return root(equations, w0 / w0.sum(), method="hybr", tol=1e-15).x


def random_cov(n, seed):
    rng = np.random.default_rng(seed)
    names = [f"A{i}" for i in range(n)]
    market = rng.normal(0, 0.008, (500, 1))
    load = rng.uniform(0.2, 1.4, n)
    load[-1] = -0.5
    x = market * load + rng.normal(0, 0.01, (500, n)) * rng.uniform(0.4, 1.5, n)
    return pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)


def meets(s, cov, budgets, label):
    got = s.call("risk_budget_weights", cov, budgets)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(cov.index),
                f"`risk_budget_weights({label})` should be a Series indexed like cov; it returned {short(got)}.")
    w = got.to_numpy(dtype=float)
    S = cov.to_numpy()
    b = budgets.reindex(cov.index).to_numpy()
    expect.true(w.min() > 0 and abs(w.sum() - 1) <= 1e-9,
                f"`risk_budget_weights({label})` should be positive and sum to one; it gives {np.round(w, 6).tolist()}.")
    sh = w * (S @ w) / (w @ S @ w)
    worst = float(np.abs(sh - b).max())
    expect.true(worst <= 1e-6, f"`risk_budget_weights({label})`: the risk shares are {np.round(sh, 7).tolist()} against "
                f"budgets {np.round(b, 7).tolist()} (worst gap {worst:.1e}).")
    return w


@check("The committee's 50/30/20", concept="opt.risk_parity",
       feedback="With budgets b, minimise 1/2 y'Sy - sum(b_i log y_i) over y > 0 and scale y to sum to one; check that each "
       "share w_i (Sigma w)_i / sigma^2 equals its budget.")
def committee(s):
    meets(s, COV, pd.Series({"MWEI": 0.5, "SGBE": 0.3, "KGLD": 0.2}), "cov, 50/30/20")


@check("Budgets that are not budgets", category="edge", concept="opt.risk_contributions",
       feedback="A budget of zero or below, a missing asset, or budgets that do not sum to one describe no long-only "
       "portfolio with those shares: raise ValueError.")
def invalid(s):
    fn = s.fn("risk_budget_weights")
    expect.raises(ValueError, fn, COV, pd.Series({"MWEI": 0.6, "SGBE": 0.4, "KGLD": 0.0}), what="risk_budget_weights(cov, a zero budget)")
    expect.raises(ValueError, fn, COV, pd.Series({"MWEI": 0.5, "SGBE": 0.3, "KGLD": 0.3}), what="risk_budget_weights(cov, budgets summing to 1.1)")


@check("FINDINGS: the committee's budget and the stress days", concept="opt.risk_contributions",
       feedback="Stress days are the returns dated in bear or high_volatility regimes, together; their covariance times "
       "252 is the stress matrix. Measure the full-period equal-risk weights on it, solve equal risk on it alone, and "
       "take the 60/40's volatility on it.")
def findings(s):
    found = s.findings(FIELDS)
    S, Ss = COV.to_numpy(), STRESS.to_numpy()
    b = budget_reference(S, np.array([0.5, 0.3, 0.2]))
    e = budget_reference(S, np.full(3, 1 / 3))
    es = budget_reference(Ss, np.full(3, 1 / 3))
    w6040 = np.array([0.6, 0.4, 0.0])
    expect.close(found["budget_mwei"], b[0], rel=1e-5, what='FINDINGS["budget_mwei"]')
    expect.close(found["erc_equity_stress"], (e * (Ss @ e) / (e @ Ss @ e))[0], rel=1e-5, what='FINDINGS["erc_equity_stress"]')
    expect.close(found["stress_erc_mwei"], es[0], rel=1e-5, what='FINDINGS["stress_erc_mwei"]')
    expect.close(found["sixty_forty_stress_vol"], math.sqrt(w6040 @ Ss @ w6040), rel=1e-9, what='FINDINGS["sixty_forty_stress_vol"]')


@check("Inputs are left unchanged", category="quality", concept="opt.risk_parity",
       feedback="Align the budgets into a new object; never reorder or write into the caller's cov or budgets.")
def no_mutation(s):
    s.expect_no_mutation("risk_budget_weights", COV.copy(), pd.Series({"KGLD": 0.2, "SGBE": 0.3, "MWEI": 0.5}))


@check("Hidden check", hidden=True, category="numerical", concept="opt.risk_parity",
       feedback="A hidden problem with nine assets, one of which hedges the rest, and uneven budgets. The shares missed "
       "their budgets by more than 1e-6: iterate to a tighter tolerance and verify with the shares, not the solver's status.")
def nine(s):
    cov = random_cov(9, 20270220)
    b = pd.Series(np.arange(1, 10) / 45.0, index=cov.index)
    meets(s, cov, b, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="opt.risk_contributions",
       feedback="A hidden problem passes the budgets in a different order from cov. Match budgets to assets by label, and "
       "index the weights like cov.")
def order(s):
    cov = random_cov(4, 20270221)
    b = pd.Series({"A3": 0.1, "A0": 0.4, "A2": 0.2, "A1": 0.3})
    meets(s, cov, b, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="opt.equal_weight",
       feedback="A hidden problem has two assets and a very small budget for one of them. Both weights must stay positive "
       "and the shares must still match to 1e-6.")
def tiny(s):
    cov = COV.loc[["MWEI", "KGLD"], ["MWEI", "KGLD"]]
    meets(s, cov, pd.Series({"MWEI": 0.99, "KGLD": 0.01}), "hidden problem")
