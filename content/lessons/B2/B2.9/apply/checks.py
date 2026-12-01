import csv

import numpy as np
from scipy.optimize import minimize

from qcheck import check, expect, short

TICKERS = ["ALD", "ARDM", "BMH", "BSA", "CGP", "ELB", "FEL", "KMP", "KSC", "LDR", "MMU", "NGB", "OKG", "QLN", "TMH", "WRH"]


def ref_cov():
    with open("prices.csv", encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r["ticker"] in TICKERS]
    dates = sorted({r["date"] for r in rows})
    close = {(r["date"], r["ticker"]): float(r["close"]) for r in rows}
    R = np.array([[close[(d, t)] / close[(p, t)] - 1 for t in TICKERS] for p, d in zip(dates[:-1], dates[1:])])
    centred = R - R.mean(axis=0)
    return 252 * centred.T @ centred / (len(R) - 1)


COV = ref_cov()


def ref_solve(cov, cap):
    """SLSQP to a very tight tolerance, then the active-set polish: exact to rounding."""
    n = len(cov)
    x = minimize(lambda w: w @ cov @ w, np.full(n, 1 / n), jac=lambda w: 2 * cov @ w, method="SLSQP", bounds=[(0, cap)] * n,
                 constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)}],
                 options={"ftol": 1e-15, "maxiter": 2000}).x
    capped, excluded = x >= cap - 1e-6, x <= 1e-6
    free = np.flatnonzero(~capped & ~excluded)
    k = len(free)
    A = np.zeros((k + 1, k + 1))
    A[:k, :k], A[:k, k], A[k, :k] = 2 * cov[np.ix_(free, free)], -1.0, 1.0
    b = np.zeros(k + 1)
    b[:k] = -2 * cov[np.ix_(free, np.flatnonzero(capped))].sum(axis=1) * cap
    b[k] = 1 - cap * capped.sum()
    sol = np.linalg.solve(A, b)
    w = np.where(capped, cap, 0.0)
    w[free] = sol[:k]
    g = 2 * cov @ w
    return w, sol[k], np.where(capped, sol[k] - g, 0.0), np.where(excluded, g - sol[k], 0.0)


EXACT = ref_solve(COV, 0.10)


def weights_of(s, cap):
    got = s.call("mandate_portfolio", COV.copy(), cap)
    w = np.asarray(got, dtype=float) if isinstance(got, (list, tuple, np.ndarray)) else got
    expect.true(isinstance(w, np.ndarray) and w.shape == (16,), f"`mandate_portfolio(cov, {cap})` should return 16 weights, but it returned {short(got)}.")
    return w


def expect_optimum(s, cap, label):
    w = weights_of(s, cap)
    expect.true(abs(w.sum() - 1) < 1e-8 and w.min() > -1e-8 and w.max() < cap + 1e-8,
                f"`{label}` breaks the mandate: the weights add up to {w.sum():.10f}, and run from {w.min():.3g} to {w.max():.6g}.")
    expect.close(float(w @ COV @ w), float(EXACT[0] @ COV @ EXACT[0]) if cap == 0.10 else float(ref_solve(COV, cap)[0] @ COV @ ref_solve(COV, cap)[0]),
                 kind="numerical", what=f"the variance of {label}")


@check(
    "covariance: annualised, in the order of the tickers",
    concept="fin.portfolio_weights",
    feedback="Pivot the closes to dates by tickers, keep the columns in the order given, take simple daily returns from "
    "the second date on, and multiply their sample covariance (ddof=1) by 252.",
)
def cov(s):
    import pandas as pd
    got = s.call("covariance", pd.read_csv("prices.csv"), TICKERS)
    expect.true(isinstance(got, np.ndarray) and got.shape == (16, 16), f"`covariance(prices, TICKERS)` should be a 16 x 16 array, but it is {short(got)}.")
    for i, j in ((0, 0), (4, 12), (9, 15), (11, 6)):
        expect.close(float(got[i, j]), float(COV[i, j]), kind="closed_form", what=f"covariance(prices, TICKERS)[{i}, {j}]")


@check(
    "mandate_portfolio: feasible, with the least variance",
    concept="calc.constrained_solvers",
    feedback="Minimise w' cov w with SLSQP, bounds (0, cap) on every weight and an equality constraint for the budget. With "
    "the default ftol the variance is right to only about five digits: tighten it to 1e-12, or polish the answer on its "
    "active set.",
)
def optimum(s):
    expect_optimum(s, 0.10, "mandate_portfolio(cov, 0.10)")


@check(
    "Your sleeve satisfies the KKT conditions",
    concept="calc.kkt",
    feedback="At the optimum, the free holdings share one marginal variance, 2 (cov w)_i = lambda; capped holdings have "
    "marginal variance at most lambda, excluded ones at least lambda. A point that fails a sign is not the minimum.",
)
def kkt_signs(s):
    w = weights_of(s, 0.10)
    g = 2 * COV @ w
    capped, excluded = w >= 0.10 - 1e-6, w <= 1e-6
    free = ~capped & ~excluded
    lam = g[free].mean()
    expect.true(np.ptp(g[free]) < 1e-5, f"The free holdings' marginal variances range over {np.ptp(g[free]):.2e}; they should be equal.")
    expect.true((lam - g[capped] >= -1e-6).all() and (g[excluded] - lam >= -1e-6).all(), "A capped or excluded holding has the wrong sign of multiplier.")


@check(
    "kkt_multipliers at the exact optimum",
    concept="calc.kkt",
    feedback="lambda is the free holdings' marginal variance. Each capped holding's multiplier is lambda less its marginal "
    "variance; each excluded holding's is its marginal variance less lambda; every other entry is zero.",
)
def multipliers(s):
    got = s.call("kkt_multipliers", EXACT[0].copy(), COV.copy(), 0.10)
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`kkt_multipliers` should return (budget, caps, floors), but it returned {short(got)}.")
    expect.close(float(got[0]), float(EXACT[1]), kind="numerical", what="kkt_multipliers(...)[0]")
    for k, name in ((1, "caps"), (2, "floors")):
        values = np.asarray(got[k], dtype=float)
        expect.true(values.shape == (16,), f"`kkt_multipliers(...)[{k}]` should hold one {name} multiplier per holding, but it is {short(got[k])}.")
        for i in range(16):
            expect.close(float(values[i]), float(EXACT[k + 1][i]), tol=1e-9, rel=1e-6, what=f"kkt_multipliers(...)[{k}][{i}] ({TICKERS[i]})")


@check(
    "kkt_multipliers refuses a portfolio that is not optimal",
    category="edge",
    concept="calc.kkt",
    feedback="Move the cap from a holding that wants more to one that wants less, and the KKT signs fail: a capped "
    "holding whose marginal variance is above lambda would have a negative multiplier. Raise ValueError.",
)
def refuses(s):
    w = EXACT[0].copy()
    w[TICKERS.index("OKG")], w[TICKERS.index("LDR")] = 0.0, 0.10
    expect.raises(ValueError, s.fn("kkt_multipliers"), w, COV.copy(), 0.10, what="kkt_multipliers(a portfolio with LDR at the cap and OKG excluded, ...)")


@check(
    "What the cap costs: the constants",
    concept="calc.lagrange_multipliers",
    feedback="Solve with the 10% cap and with no cap (a cap of 1). AT_CAP lists the tickers at 10%, sorted. CAP_PRICE is "
    "minus the sum of the cap multipliers; CAP_PRICE_CHECK is the central difference of the minimum variance between caps "
    "of 0.099 and 0.101. They should agree.",
)
def constants(s):
    unc = ref_solve(COV, 1.0)[0]
    expect.close(float(s.var("CAPPED_VOL")), float(np.sqrt(EXACT[0] @ COV @ EXACT[0])), kind="numerical", what="CAPPED_VOL")
    expect.close(float(s.var("UNCAPPED_VOL")), float(np.sqrt(unc @ COV @ unc)), kind="numerical", what="UNCAPPED_VOL")
    expect.equal(list(s.var("AT_CAP")), sorted(t for t, w in zip(TICKERS, EXACT[0]) if w >= 0.1 - 1e-6), what="AT_CAP")
    price = -float(EXACT[2].sum())
    expect.close(float(s.var("CAP_PRICE")), price, rel=1e-4, what="CAP_PRICE")
    expect.close(float(s.var("CAP_PRICE_CHECK")), price, rel=1e-4, what="CAP_PRICE_CHECK")
    sleeve = np.asarray(s.var("SLEEVE"), dtype=float)
    expect.close(float(sleeve @ COV @ sleeve), float(EXACT[0] @ COV @ EXACT[0]), kind="numerical", what="the variance of SLEEVE")


@check(
    "Hidden check",
    hidden=True,
    concept="calc.constrained_solvers",
    feedback="A hidden case uses another cap. A different cap binds on a different set of holdings, so nothing about the "
    "10% answer, such as which names are capped, may be built into the solver.",
)
def other_cap(s):
    expect_optimum(s, 0.12, "the mandate portfolio with another cap")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.kkt",
    feedback="A hidden case uses a cap so loose that it never binds. Complementary slackness: every cap multiplier is then "
    "zero, and the portfolio is the long-only minimum-variance portfolio.",
)
def loose_cap(s):
    w = weights_of(s, 0.30)
    unc = ref_solve(COV, 1.0)[0]
    expect.close(float(w @ COV @ w), float(unc @ COV @ unc), kind="numerical", what="the variance with a cap that never binds")
    got = s.call("kkt_multipliers", unc.copy(), COV.copy(), 0.30)
    expect.true(np.allclose(np.asarray(got[1], dtype=float), 0.0, atol=1e-12), "With a cap that never binds, every cap multiplier should be zero.")
