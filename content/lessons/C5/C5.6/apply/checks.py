import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq, linprog

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv")
T = sorted(_sec.loc[_sec["currency"] == "USD", "ticker"])
_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
R = _px[T].pct_change().iloc[1:]
_d = pd.Series(R.index, index=R.index)
QE = [d for d in _d.groupby([R.index.year, R.index.quarter]).max()
      if d == d + pd.offsets.BQuarterEnd(0) and R.index.get_loc(d) + 1 >= 252]
FIELDS = {"holdings_naive": "number", "holdings_robust": "number", "worst_case_robust": "number",
          "worst_case_naive": "number", "turnover_naive": "number", "turnover_robust": "number", "advice": "text"}
FEAS, OPT = 2e-4, 1e-4     # c5_definitions.md section 8: SCS at its defaults, clipped, misses by 1e-4


def inputs(window):
    return window.mean() * 252, window.cov() * 252, window.std() * math.sqrt(252) / math.sqrt(len(window) / 252)


def qp(P, q, cap):
    """Exact min 1/2 x'Px + q'x s.t. 1'x = 1, 0 <= x <= cap (P positive definite): primal active-set method."""
    n = len(q)
    A = np.ones((1, n))
    G = np.vstack([-np.eye(n), np.eye(n)])
    h = np.r_[np.zeros(n), np.full(n, cap)]
    x = linprog(np.zeros(n), A_eq=A, b_eq=[1.0], bounds=[(0, cap)] * n, method="highs").x
    W = [i for i in range(2 * n) if G[i] @ x >= h[i] - 1e-12]
    keep = []
    for i in W:
        if np.linalg.matrix_rank(np.vstack([A, G[keep + [i]]]), tol=1e-10) == 2 + len(keep):
            keep.append(i)
    W = keep
    for _ in range(1000):
        C = np.vstack([A, G[W]]) if W else A
        m = len(C)
        sol = np.linalg.lstsq(np.block([[P, C.T], [C, np.zeros((m, m))]]), np.r_[-(P @ x + q), np.zeros(m)], rcond=None)[0]
        p, lam = sol[:n], sol[n + 1:]
        if np.linalg.norm(p) <= 1e-13:
            if not W or lam.min() >= -1e-13:
                return np.clip(x, 0, cap)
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


def reference(mu, S, s, delta, kappa, cap):
    """Exact robust optimum: s* solves s = ||s * w(s)||, w(s) the QP with the extra penalty kappa / (2 s) w' diag(s^2) w."""
    if kappa == 0:
        return qp(delta * S, -mu, cap)
    D2 = np.diag(s ** 2)

    def w_of(t):
        return qp(delta * S + kappa / t * D2, -mu, cap)
    lo = float(np.linalg.norm(s * qp(2 * D2, np.zeros(len(mu)), cap)))
    hi = float(np.linalg.norm(s * qp(delta * S, -mu, cap)))
    if hi - lo < 1e-14:
        return w_of(hi)
    return w_of(brentq(lambda t: np.linalg.norm(s * w_of(t)) - t, lo, hi, xtol=1e-15, rtol=1e-15, maxiter=500))


def objective(w, mu, S, s, delta, kappa):
    return float(w @ mu - kappa * np.linalg.norm(s * w) - delta / 2 * w @ S @ w)


def judged(s_, mu, cov, se, delta, kappa, cap, label):
    got = s_.call("robust_weights", mu, cov, se, delta, kappa, cap)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(mu.index),
                f"`robust_weights({label})` should return a Series indexed like mu; it returned {short(got)}.")
    w = got.to_numpy(dtype=float)
    S = cov.loc[mu.index, mu.index].to_numpy(float)
    m, s = mu.to_numpy(float), se.reindex(mu.index).to_numpy(float)
    expect.true(w.min() >= -FEAS and w.max() <= cap + FEAS and abs(w.sum() - 1) <= FEAS,
                f"`robust_weights({label})` breaks a constraint: weights from {w.min():.2e} to {w.max():.6f}, summing to "
                f"{w.sum():.8f} (long-only, at most {cap}, fully invested, each to within 0.0002).")
    best = objective(reference(m, S, s, delta, kappa, cap), m, S, s, delta, kappa)
    mine = objective(w, m, S, s, delta, kappa)
    expect.true(mine >= best - OPT, f"`robust_weights({label})`: worst-case utility {mine:.8f}, but an allowed portfolio "
                f"reaches {best:.8f}. Check the objective: the penalty is kappa times the Euclidean norm of se * w (not se'w), and "
                "the risk term is delta / 2 w' Sigma w.")
    return got


@check("The sleeve on 2026-09-30 at kappa = 2", concept="opt.uncertainty_sets",
       feedback="The worst case over the ellipsoid takes kappa ||se * w||_2 off the estimated return; maximise that minus "
       "delta / 2 w' Sigma w with the budget, w >= 0 and w <= cap.")
def firm(s):
    mu, cov, se = inputs(R.loc[:QE[-1]].iloc[-252:])
    judged(s, mu, cov, se, 4.0, 2.0, 0.10, "mu, cov, se, 4.0, 2.0, cap=0.10")


@check("kappa = 0 is the ordinary problem", concept="opt.shrinkage_inputs",
       feedback="With no uncertainty the worst case is the estimate itself: the answer is C5.1's long-only utility optimum.")
def zero(s):
    mu, cov, se = inputs(R.loc[:QE[3]].iloc[-252:])
    judged(s, mu, cov, se, 4.0, 0.0, 0.10, "mu, cov, se, 4.0, 0.0, cap=0.10 on 2025-09-30")


@check("Inputs are left unchanged", category="quality", concept="opt.uncertainty_sets",
       feedback="Align copies of the inputs; never reorder or edit the caller's Series and DataFrame.")
def no_mutation(s):
    mu, cov, se = inputs(R.loc[:QE[-1]].iloc[-252:])
    s.expect_no_mutation("robust_weights", mu.copy(), cov.iloc[::-1, ::-1].copy(), se.iloc[::-1].copy(), 4.0, 1.0, 0.10)


@check("FINDINGS: what the worst case buys", concept="port.estimation_error",
       feedback="Recompute each quarter end on its own 252 returns, at kappa 0 and 2; turnover is the sum of absolute weight "
       "changes between consecutive quarter ends, averaged over the seven moves; a worst-case utility is the objective "
       "with kappa = 2.")
def findings(s):
    found = s.findings(FIELDS)
    recs = {0: [], 2: []}
    for q in QE:
        mu, cov, se = inputs(R.loc[:q].iloc[-252:])
        m, S, sv = mu.to_numpy(), cov.to_numpy(), se.to_numpy()
        for k in recs:
            recs[k].append(reference(m, S, sv, 4.0, k, 0.10))
    mu, cov, se = inputs(R.loc[:QE[-1]].iloc[-252:])
    m, S, sv = mu.to_numpy(), cov.to_numpy(), se.to_numpy()
    expect.equal(int(found["holdings_naive"]), int((recs[0][-1] > 1e-4).sum()), what='FINDINGS["holdings_naive"]')
    expect.equal(int(found["holdings_robust"]), int((recs[2][-1] > 1e-4).sum()), what='FINDINGS["holdings_robust"]')
    expect.close(found["worst_case_robust"], objective(recs[2][-1], m, S, sv, 4.0, 2.0), tol=2e-4, what='FINDINGS["worst_case_robust"]')
    # The naive portfolio is not optimal for the kappa = 2 objective, so a solver's small error in its weights moves
    # this figure at first order: compare it with the player's own kappa = 0 portfolio tightly, the reference loosely.
    own = s.call("robust_weights", mu, cov, se, 4.0, 0.0, 0.10).reindex(mu.index).to_numpy(float)
    expect.close(found["worst_case_naive"], objective(own, m, S, sv, 4.0, 2.0), tol=1e-6,
                 what='FINDINGS["worst_case_naive"] (the worst case of your own kappa = 0 portfolio)')
    expect.close(found["worst_case_naive"], objective(recs[0][-1], m, S, sv, 4.0, 2.0), tol=5e-4, what='FINDINGS["worst_case_naive"]')
    for k, key in ((0, "turnover_naive"), (2, "turnover_robust")):
        W = np.array(recs[k])
        expect.close(found[key], np.abs(np.diff(W, axis=0)).sum(axis=1).mean(), tol=5e-3, what=f'FINDINGS["{key}"]')


def random_case(n, seed):
    rng = np.random.default_rng(seed)
    tickers = [f"U{i:02d}" for i in range(n)]
    x = rng.normal(0, 0.009, (252, 1)) * rng.uniform(0.5, 1.5, n) + rng.normal(0, 0.012, (252, n)) * rng.uniform(0.6, 2.0, n)
    x = x + rng.normal(0.0004, 0.0006, n)
    window = pd.DataFrame(x, columns=tickers)
    return inputs(window)


@check("Hidden check", hidden=True, category="numerical", concept="opt.uncertainty_sets",
       feedback="A hidden universe with a large uncertainty set, caps that bind and labels in a different order in each input. "
       "Either the worst case was not the Euclidean norm of se * w, a constraint was missed, or the inputs were matched by "
       "position instead of by label.")
def hidden_large(s):
    mu, cov, se = random_case(9, 20261203)
    judged(s, mu, cov.iloc[::-1, ::-1], se.sample(frac=1.0, random_state=3), 3.0, 5.0, 0.25, "hidden problem")


@check("Hidden check", hidden=True, category="numerical", concept="opt.shrinkage_inputs",
       feedback="A hidden universe where the uncertainty set is small and only a few shares are held. The answer should be "
       "the exact optimum of the worst-case objective, feasible to 0.0002.")
def hidden_small(s):
    mu, cov, se = random_case(12, 20261204)
    judged(s, mu, cov, se, 6.0, 0.3, 0.30, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="opt.uncertainty_sets",
       feedback="A hidden universe where the cap times the number of shares is below one, so no fully invested portfolio "
       "exists. Raise ValueError beginning \"infeasible\" instead of returning a solver's best effort.")
def hidden_infeasible(s):
    mu, cov, se = random_case(6, 20261205)
    err = expect.raises(ValueError, s.fn("robust_weights"), mu, cov, se, 4.0, 1.0, 0.15, what="robust_weights(hidden problem)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")
