import csv

import numpy as np
from scipy.optimize import minimize

from qcheck import check, expect, short

FUNDS = ["MWEI", "SGBE", "KGLD"]
MU = np.array([0.07, 0.04, 0.045])
MU_LOW_GOLD = np.array([0.07, 0.04, 0.035])


def ref_cov():
    navs = {}
    with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            if r["fund_id"] in FUNDS:
                navs.setdefault(r["fund_id"], []).append((r["date"], float(r["nav"])))
    cols = []
    for fund in FUNDS:
        v = [x for _, x in sorted(navs[fund])]
        cols.append([b / a - 1 for a, b in zip(v[:-1], v[1:])])
    R = np.array(cols).T
    c = R - R.mean(axis=0)
    return 252 * c.T @ c / (len(R) - 1)


COV = ref_cov()


def ref_solve(mu, t):
    """Tight SLSQP, then the exact solution on its active set: (weights, lambda, gamma, floors)."""
    n = len(mu)
    x = minimize(lambda w: w @ COV @ w, np.full(n, 1 / n), jac=lambda w: 2 * COV @ w, method="SLSQP", bounds=[(0, None)] * n,
                 constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}, {"type": "ineq", "fun": lambda w: mu @ w - t}],
                 options={"ftol": 1e-15, "maxiter": 2000}).x
    free = np.flatnonzero(x > 1e-7)
    binding = abs(mu @ x - t) < 1e-7
    k = len(free)
    size = k + 1 + int(binding)
    A, b = np.zeros((size, size)), np.zeros(size)
    A[:k, :k], A[:k, k], A[k, :k], b[k] = 2 * COV[np.ix_(free, free)], -1.0, 1.0, 1.0
    if binding:
        A[:k, k + 1], A[k + 1, :k], b[k + 1] = -mu[free], mu[free], t
    sol = np.linalg.solve(A, b)
    w = np.zeros(n)
    w[free] = sol[:k]
    lam, gam = sol[k], (sol[k + 1] if binding else 0.0)
    g = 2 * COV @ w
    floors = np.where(w == 0, g - lam - gam * mu, 0.0)
    return w, lam, gam, floors


def variance(w):
    return float(w @ COV @ w)


def portfolio(s, mu, t, label):
    got = s.call("efficient_portfolio", mu.copy(), COV.copy(), t)
    w = np.asarray(got, dtype=float) if isinstance(got, (list, tuple, np.ndarray)) else got
    expect.true(isinstance(w, np.ndarray) and w.shape == (3,), f"`{label}` should return three weights, but it returned {short(got)}.")
    expect.true(abs(w.sum() - 1) < 1e-8 and w.min() > -1e-8 and mu @ w > t - 1e-8,
                f"`{label}` breaks a constraint: weights add up to {w.sum():.10f}, the smallest is {w.min():.3g}, the expected return {mu @ w:.6f}.")
    expect.close(variance(w), variance(ref_solve(mu, t)[0]), kind="numerical", what=f"the variance of {label}")
    return w


@check(
    "fund_covariance: annualised, in the order given",
    concept="calc.objective_design",
    feedback="Pivot `nav` to dates by funds, keep the columns in the order of `funds`, take simple daily returns from the "
    "second date on, and multiply the sample covariance (ddof=1) by 252.",
)
def cov(s):
    import pandas as pd
    got = s.call("fund_covariance", pd.read_csv("fund_prices.csv"), FUNDS)
    expect.true(isinstance(got, np.ndarray) and got.shape == (3, 3), f"`fund_covariance(fund_prices, FUNDS)` should be a 3 x 3 array, but it is {short(got)}.")
    for i, j in ((0, 0), (0, 1), (1, 2), (2, 2)):
        expect.close(float(got[i, j]), float(COV[i, j]), kind="closed_form", what=f"fund_covariance(fund_prices, FUNDS)[{i}, {j}]")


@check(
    "efficient_portfolio: the family's 5% portfolio",
    concept="calc.constrained_solvers",
    feedback="Minimise w' cov w with SLSQP: the budget as an equality constraint, the target as an inequality "
    "(mu @ w - target >= 0), and bounds (0, None). Tighten ftol: the variance is checked to one part in a million.",
)
def family(s):
    portfolio(s, MU, 0.05, "efficient_portfolio(MU, cov, 0.05)")


@check(
    "kkt_report at the exact optimum, and the price confirmed by re-solving",
    concept="calc.kkt",
    feedback="With the target binding and all three funds held, 2 (cov w)_i = lambda + gamma mu_i for every fund: solve "
    "for lambda and gamma. gamma must equal the slope of the least variance against the target, which frontier_slope "
    "measures by re-solving either side of it.",
)
def report(s):
    w, lam, gam, floors = ref_solve(MU, 0.05)
    got = s.call("kkt_report", w.copy(), MU.copy(), COV.copy(), 0.05)
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`kkt_report` should return (budget, return_price, floors), but it returned {short(got)}.")
    expect.close(float(got[0]), lam, tol=1e-9, rel=1e-6, what="kkt_report(...)[0]")
    expect.close(float(got[1]), gam, kind="numerical", what="kkt_report(...)[1]")
    expect.close(float(s.call("frontier_slope", MU.copy(), COV.copy(), 0.05, 1e-4)), gam, rel=1e-4, what="frontier_slope(MU, cov, 0.05, 1e-4)")


@check(
    "The family's constants",
    concept="calc.lagrange_multipliers",
    feedback="ABIODUN is the 5% portfolio and ABIODUN_VOL its volatility. RETURN_PRICE is its gamma. sigma = sqrt(V), so "
    "d sigma/dt = gamma / (2 sigma), and VOL_PER_POINT is 0.01 times that. CAUTIOUS is the portfolio for a 4% target.",
)
def constants(s):
    w, lam, gam, _ = ref_solve(MU, 0.05)
    vol = np.sqrt(variance(w))
    found = np.asarray(s.var("ABIODUN"), dtype=float)
    expect.close(variance(found), variance(w), kind="numerical", what="the variance of ABIODUN")
    expect.close(float(s.var("ABIODUN_VOL")), vol, kind="numerical", what="ABIODUN_VOL")
    expect.close(float(s.var("RETURN_PRICE")), gam, rel=1e-4, what="RETURN_PRICE")
    expect.close(float(s.var("VOL_PER_POINT")), 0.01 * gam / (2 * vol), rel=1e-4, what="VOL_PER_POINT")
    cautious = np.asarray(s.var("CAUTIOUS"), dtype=float)
    expect.close(variance(cautious), variance(ref_solve(MU, 0.04)[0]), kind="numerical", what="the variance of CAUTIOUS")


@check(
    "A slack target has no price",
    concept="calc.kkt",
    feedback="The least-variance long-only portfolio already expects about 4.46%, so a 4% target does not bind: its "
    "multiplier is zero (complementary slackness), lambda is the common marginal variance, and the portfolio is the "
    "same as with no target at all.",
)
def slack(s):
    w, lam, gam, _ = ref_solve(MU, 0.04)
    got = s.call("kkt_report", w.copy(), MU.copy(), COV.copy(), 0.04)
    expect.close(float(got[1]), 0.0, tol=1e-12, what="kkt_report(the 4% portfolio, ...)[1]")
    expect.close(float(got[0]), lam, tol=1e-9, rel=1e-6, what="kkt_report(the 4% portfolio, ...)[0]")
    portfolio(s, MU, 0.04, "efficient_portfolio(MU, cov, 0.04)")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="calc.objective_design",
    feedback="Build new arrays inside your functions; the caller's expected returns and covariance must not change.",
)
def untouched(s):
    s.expect_no_mutation("efficient_portfolio", MU.copy(), COV.copy(), 0.05)
    s.expect_no_mutation("kkt_report", ref_solve(MU, 0.05)[0], MU.copy(), COV.copy(), 0.05)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.convex_sets_functions",
    feedback="A hidden case asks for more than the best fund's expected return. No long-only mixture can beat its best "
    "ingredient, so the feasible set is empty: raise ValueError rather than return a portfolio that breaks a rule.",
)
def infeasible(s):
    expect.raises(ValueError, s.fn("efficient_portfolio"), MU.copy(), COV.copy(), 0.075, what="efficient_portfolio(MU, cov, a target above every fund)")


@check(
    "Hidden check",
    hidden=True,
    concept="calc.kkt",
    feedback="A hidden case lowers one fund's expected return so that, at a higher target, the optimum holds none of it. "
    "That fund's floor binds: its multiplier is its marginal variance less lambda and gamma times its expected return, "
    "and it must be positive. The other two funds' equations still fix lambda and gamma.",
)
def floor_binds(s):
    w = portfolio(s, MU_LOW_GOLD, 0.055, "efficient_portfolio(other expected returns, cov, 0.055)")
    exact, lam, gam, floors = ref_solve(MU_LOW_GOLD, 0.055)
    got = s.call("kkt_report", exact.copy(), MU_LOW_GOLD.copy(), COV.copy(), 0.055)
    expect.close(float(got[1]), gam, kind="numerical", what="the return multiplier with a binding floor")
    expect.close(float(np.asarray(got[2], dtype=float)[2]), float(floors[2]), tol=1e-9, rel=1e-6, what="the floor multiplier")
