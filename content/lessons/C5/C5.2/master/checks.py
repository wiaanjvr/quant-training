import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

FUNDS = ["MWEI", "MWEF", "HAEF", "SGBE", "KGLD"]
MU = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(FUNDS)
_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
COV = _nav[FUNDS].pct_change().iloc[1:].cov() * 252
RF = 0.03303
FIELDS = {"mwei_weight": "number", "mwei_down": "number", "haef_up": "number", "sgbe_down": "number",
          "smallest_move": "number", "advice": "text"}


def active_set(P, A, b, G, h, x):
    """Primal active-set method (Nocedal and Wright 16.3) for min 1/2 x'Px s.t. Ax = b, Gx <= h, from a feasible x,
    starting with a linearly independent set of the constraints active there. Exact up to rounding."""
    n = len(x)
    W = []
    for i in range(len(G)):
        if G[i] @ x >= h[i] - 1e-12:
            M = np.vstack([A, G[W + [i]]])
            if np.linalg.matrix_rank(M, tol=1e-10) == len(M):
                W.append(i)
    for _ in range(500):
        C = np.vstack([A] + ([G[W]] if W else []))
        m = len(C)
        K = np.block([[P, C.T], [C, np.zeros((m, m))]])
        sol = np.linalg.lstsq(K, np.r_[-(P @ x), np.zeros(m)], rcond=None)[0]
        p, lam = sol[:n], sol[n + len(A):]
        if np.linalg.norm(p) <= 1e-12 * max(1.0, np.linalg.norm(x)):
            if not W or lam.min() >= -1e-12:
                return x
            W.pop(int(np.argmin(lam)))
            continue
        alpha, block = 1.0, None
        for i in range(len(G)):
            if i not in W and G[i] @ p > 1e-14:
                t = (h[i] - G[i] @ x) / (G[i] @ p)
                if t < alpha:
                    alpha, block = max(t, 0.0), i
        x = x + alpha * p
        if block is not None:
            W.append(block)
    raise RuntimeError("reference solver did not converge")


def max_sharpe(m, S, rf, cap):
    """Exact long-only, capped maximum Sharpe via the y-transform, started from the best single feasible scaling."""
    n, e = len(m), m - rf
    G = np.vstack([-np.eye(n), np.eye(n) - cap * np.ones((n, n))])
    k = int(np.ceil(1 / cap - 1e-12))
    order = np.argsort(-e)
    w0 = np.zeros(n)
    w0[order[:k]] = 1.0 / k                     # feasible weights on the k best excess returns
    y0 = w0 / (e @ w0)
    y = active_set(2 * S, e[None, :], np.array([1.0]), G, np.zeros(2 * n), y0)
    return y / y.sum()


def shape(w, cap, tol=1e-9):
    return tuple(0 if x <= tol else 2 if x >= cap - tol else 1 for x in w)


def first_change(m, S, rf, cap, k, direction, limit):
    base = shape(max_sharpe(m, S, rf, cap), cap)

    def changed(t):
        x = m.copy(); x[k] += direction * t
        return shape(max_sharpe(x, S, rf, cap), cap) != base

    lo = 0.0
    while lo < limit:
        hi = min(lo + 0.0025, limit)
        if changed(hi):
            for _ in range(24):
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if changed(mid) else (mid, hi)
            return direction * (lo + hi) / 2
        lo = hi
    return direction * limit


def reference(mu, cov, rf, cap, limit):
    m, S = mu.to_numpy(), cov.loc[mu.index, mu.index].to_numpy()
    return pd.DataFrame([[first_change(m, S, rf, cap, k, d, limit) for d in (-1, 1)] for k in range(len(m))],
                        index=mu.index, columns=["down", "up"])


def random_problem(n, seed, low=None):
    rng = np.random.default_rng(seed)
    names = [f"F{i}" for i in range(n)]
    x = rng.normal(0, 0.01, (500, n)) + rng.normal(0, 0.006, (500, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    mu = pd.Series(rng.uniform(0.04, 0.09, n), index=names)
    if low is not None:
        mu.iloc[low] = 0.02
    return mu, cov


def report_ok(s, mu, cov, rf, cap, limit, label):
    got = s.call("stability_intervals", mu, cov, rf, cap, limit)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(mu.index) and list(got.columns) == ["down", "up"],
                f"`stability_intervals({label})` should be a DataFrame indexed {list(mu.index)} with the columns "
                f"['down', 'up']; it returned {short(got)}.")
    ref = reference(mu, cov, rf, cap, limit)
    for name in mu.index:
        for col in ("down", "up"):
            expect.close(float(got.loc[name, col]), float(ref.loc[name, col]), tol=1e-5,
                         what=f"stability_intervals({label}).loc['{name}', '{col}']")


@check("The five funds' report", concept="opt.input_sensitivity",
       feedback="For each fund and each direction, the first shift at which the set of funds at zero, at the cap and in "
       "between changes; plus or minus the limit when none does. A bisection over the whole range can find a later "
       "change: scan first, then bisect the first bracket.")
def funds(s):
    report_ok(s, MU, COV, RF, 0.5, 0.05, "mu, cov, rf, cap=0.5")


@check("FINDINGS: the five funds", concept="opt.max_sharpe",
       feedback="MWEI's weight in the long-only maximum-Sharpe portfolio with a 50% cap, three entries of the report, and "
       "the smallest absolute entry of the report.")
def findings(s):
    found = s.findings(FIELDS)
    m, S = MU.to_numpy(), COV.to_numpy()
    w = max_sharpe(m, S, RF, 0.5)
    ref = reference(MU, COV, RF, 0.5, 0.05)
    expect.close(found["mwei_weight"], w[0], tol=1e-4, what='FINDINGS["mwei_weight"]')
    expect.close(found["mwei_down"], ref.loc["MWEI", "down"], tol=1e-5, what='FINDINGS["mwei_down"]')
    expect.close(found["haef_up"], ref.loc["HAEF", "up"], tol=1e-5, what='FINDINGS["haef_up"]')
    expect.close(found["sgbe_down"], ref.loc["SGBE", "down"], tol=1e-5, what='FINDINGS["sgbe_down"]')
    expect.close(found["smallest_move"], float(ref.abs().to_numpy().min()), tol=1e-5, what='FINDINGS["smallest_move"]')


@check("Inputs are left unchanged", category="quality", concept="opt.input_sensitivity",
       feedback="Shift copies of the expected returns; never write a shift into the caller's mu.")
def no_mutation(s):
    mu, cov = random_problem(3, 20270120)
    s.expect_no_mutation("stability_intervals", mu.copy(), cov.copy(), 0.03, 1.0, 0.02)


@check("Hidden check", hidden=True, category="numerical", concept="opt.input_sensitivity",
       feedback="A hidden problem with a cap that binds. Your break-evens differed from the first change of shape by more "
       "than 1e-5: a weight arriving at or leaving the cap is a change of shape too, and the solver must be accurate "
       "enough to tell a weight within 1e-6 of a bound.")
def capped(s):
    mu, cov = random_problem(4, 20270121)
    report_ok(s, mu, cov, 0.03, 0.35, 0.03, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="opt.max_sharpe",
       feedback="A hidden problem includes an asset whose expected return is below cash. Moving it down changes nothing "
       "(report minus the limit); moving it up eventually brings it into the portfolio.")
def below_cash(s):
    mu, cov = random_problem(4, 20270122, low=1)
    report_ok(s, mu, cov, 0.03, 1.0, 0.06, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="la.conditioning",
       feedback="A hidden problem passes the covariance in another order and includes two near-identical assets. Match "
       "assets by name, and expect a very small shift to swap the near-duplicates.")
def twins(s):
    rng = np.random.default_rng(20270123)
    base = rng.normal(0, 0.01, (600, 1))
    x = np.hstack([base + rng.normal(0, 0.0004, (600, 1)), base + rng.normal(0, 0.0004, (600, 1)),
                   rng.normal(0, 0.004, (600, 1)) - 0.3 * base])
    names = ["T1", "T2", "B"]
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    mu = pd.Series([0.08, 0.079, 0.04], index=names)
    report_ok(s, mu, cov.loc[["B", "T2", "T1"], ["B", "T2", "T1"]], 0.03, 1.0, 0.02, "hidden problem")
