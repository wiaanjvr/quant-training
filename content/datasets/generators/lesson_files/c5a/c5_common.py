"""Shared inputs and reference solvers for C5.1 to C5.5 (docs/briefs/c5_definitions.md).

Run every script in this folder with the sandbox interpreter (backend/sandbox/.venv/bin/python). The reference
solvers here are independent of cvxpy: closed forms, active-set enumeration, a primal active-set QP method with a
KKT certificate, and scipy's linprog (HiGHS) for linear programmes. cvxpy appears only in cross-checks.
"""
from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog, lsq_linear

ROOT = Path("/Users/wiaanjvr/Documents/quant-training")
D = ROOT / "content/datasets/v1"
HERE = Path(__file__).resolve().parent
AS_OF = pd.Timestamp("2026-10-30")
ERP = 0.05                      # C4.7's equity risk premium assumption
FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MODELS = {"cautious": {"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "income": {"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05},
          "balanced": {"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}, "growth": {"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05},
          "flagship": {"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}}


# ---------------------------------------------------------------------------------------------------- data
def fund_returns(funds=FUNDS):
    nav = pd.read_csv(D / "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
    return nav[list(funds)].pct_change().iloc[1:]


def fund_cov(funds=FUNDS):
    return fund_returns(funds).cov() * 252


def curves():
    return pd.read_csv(D / "finance/yield_curves.csv", parse_dates=["date"])


def latest_yield(currency="USD", tenor="3M"):
    c = curves()
    row = c[(c.currency == currency) & (c.tenor == tenor) & (c.date == AS_OF)]
    return float(row["yield"].iloc[0])


def cma_table():
    """The investment committee's capital market assumptions (c5_definitions.md section 1)."""
    cash = latest_yield("USD", "3M")
    y5, y10 = latest_yield("USD", "5Y"), latest_yield("USD", "10Y")
    macro = pd.read_csv(D / "finance/macro_monthly.csv")
    infl = float(macro[(macro.currency == "USD") & (macro.month == "2026-10")]["inflation_yoy"].iloc[0])
    funds = pd.read_csv(D / "finance/funds.csv").set_index("fund_id")
    charge = funds["ongoing_charge"]
    bond = (1 + (y5 + y10) / 4) ** 2 - 1          # average 5Y/10Y par yield, semi-annual, as an annual effective rate
    rows = [
        ("MWEI", cash + 1.00 * ERP - charge["MWEI"], "cash 3M yield + 1.00 x ERP 0.05 - charge 0.0012 (index tracker, beta 1)"),
        ("MWEF", cash + 1.00 * ERP - charge["MWEF"], "cash 3M yield + 1.00 x ERP 0.05 - charge 0.0045 (index tracker, beta 1)"),
        ("HAEF", cash + 1.05 * ERP - charge["HAEF"], "cash 3M yield + 1.05 x ERP 0.05 - charge 0.0140 (beta 1.05 from C4.7, no alpha assumed)"),
        ("SGBE", bond - charge["SGBE"], "average of USD 5Y and 10Y par yields as an annual effective rate - charge 0.0015"),
        ("KGLD", infl - charge["KGLD"], "US CPI inflation, 12 months to October 2026 (gold holds its real value) - charge 0.0025"),
    ]
    return pd.DataFrame(rows, columns=["fund", "expected_return", "basis"]).assign(
        expected_return=lambda d: d.expected_return.round(6))


def cma(funds=FUNDS):
    return cma_table().set_index("fund")["expected_return"].reindex(list(funds))


# ------------------------------------------------------------------------------------------- closed forms
def abcd(mu, S):
    one = np.ones(len(mu))
    a, b = np.linalg.solve(S, one), np.linalg.solve(S, mu)
    A, B, C = one @ a, one @ b, mu @ b
    return A, B, C, A * C - B * B


def utility_weights(mu, S, delta):
    """argmax mu'w - delta/2 w'S w subject to 1'w = 1: solve [delta S, 1; 1', 0][w; eta] = [mu; 1]."""
    n = len(mu)
    K = np.block([[delta * S, np.ones((n, 1))], [np.ones((1, n)), np.zeros((1, 1))]])
    return np.linalg.solve(K, np.r_[mu, 1.0])[:n]


# ------------------------------------------------------------------------------- generic QP with certificate
def kkt_residual(P, q, A, b, G, h, x, act_tol=1e-7):
    """Best stationarity residual over multipliers nu (free) and lambda >= 0 on the active inequalities.
    Returns (relative residual, nu, lambda_full)."""
    g = P @ x + q
    act = np.where(G @ x >= h - act_tol)[0] if G is not None and len(G) else np.array([], int)
    cols, lo, hi = [], [], []
    if A is not None and len(A):
        cols.append(A.T); lo += [-np.inf] * len(A); hi += [np.inf] * len(A)
    if len(act):
        cols.append(G[act].T); lo += [0.0] * len(act); hi += [np.inf] * len(act)
    if not cols:
        return float(np.linalg.norm(g) / max(1.0, np.linalg.norm(q))), np.array([]), np.zeros(0 if G is None else len(G))
    M = np.hstack(cols)
    res = lsq_linear(M, -g, bounds=(lo, hi), method="bvls", tol=1e-15, lsmr_tol=None)
    r = M @ res.x + g
    scale = max(1e-12, np.linalg.norm(P @ x), np.linalg.norm(q))
    neq = 0 if A is None else len(A)
    lam = np.zeros(0 if G is None else len(G))
    lam[act] = res.x[neq:]
    return float(np.linalg.norm(r) / scale), res.x[:neq], lam


def qp_active_set(P, q, A, b, G, h, x0=None, max_iter=500):
    """Primal active-set method for min 1/2 x'Px + q'x s.t. Ax = b, Gx <= h with P positive definite
    (Nocedal and Wright, Algorithm 16.3). Starts from a feasible point found by linprog. Returns x or None if
    the constraints are infeasible."""
    n = P.shape[0]
    A = np.zeros((0, n)) if A is None else np.atleast_2d(A)
    b = np.zeros(0) if b is None else np.atleast_1d(b)
    G = np.zeros((0, n)) if G is None else np.atleast_2d(G)
    h = np.zeros(0) if h is None else np.atleast_1d(h)
    if x0 is None:
        lp = linprog(np.zeros(n), A_ub=G if len(G) else None, b_ub=h if len(h) else None,
                     A_eq=A if len(A) else None, b_eq=b if len(b) else None, bounds=[(None, None)] * n, method="highs")
        if lp.status != 0:
            return None
        x = lp.x.copy()
    else:
        x = np.asarray(x0, float).copy()
    W = [i for i in range(len(G)) if G[i] @ x >= h[i] - 1e-10]
    # keep a linearly independent working set
    def independent(rows):
        keep = []
        for i in rows:
            M = np.vstack([A] + [G[keep + [i]]]) if (len(A) or keep) else G[[i]]
            if np.linalg.matrix_rank(M, tol=1e-10) == M.shape[0]:
                keep.append(i)
        return keep
    W = independent(W)
    for _ in range(max_iter):
        C = np.vstack([A, G[W]]) if len(W) else A
        m = C.shape[0]
        g = P @ x + q
        K = np.block([[P, C.T], [C, np.zeros((m, m))]]) if m else P
        rhs = np.r_[-g, np.zeros(m)]
        sol = np.linalg.lstsq(K, rhs, rcond=None)[0]
        p = sol[:n]
        if np.linalg.norm(p) <= 1e-12 * max(1.0, np.linalg.norm(x)):
            mult = sol[n:]                      # P p + C's = -g at p = 0 gives P x + q + C's = 0
            lam = mult[len(A):]
            if len(W) == 0 or lam.min() >= -1e-12:
                return x
            W.pop(int(np.argmin(lam)))
            continue
        # step length
        alpha, block = 1.0, None
        for i in range(len(G)):
            if i in W:
                continue
            gp = G[i] @ p
            if gp > 1e-14:
                t = (h[i] - G[i] @ x) / gp
                if t < alpha:
                    alpha, block = max(t, 0.0), i
        x = x + alpha * p
        if block is not None:
            W.append(block)
    raise RuntimeError("active-set method did not converge")


def min_variance(S, A=None, b=None, G=None, h=None):
    """Minimum of w'Sw (annual variance) under the given constraints; the budget 1'w = 1 must be in A, b."""
    return qp_active_set(2 * np.asarray(S, float), np.zeros(len(S)), A, b, G, h)


# ----------------------------------------------------------------------- box-constrained problems, enumerated
def enumerate_box(S, mu=None, lower=None, upper=None, target=None, delta=None):
    """Independent formulation for small problems with bounds lower <= w <= upper and 1'w = 1: every assignment of
    each asset to its lower bound, its upper bound or free. Objective: variance (target None or a target return)
    or, with delta, the utility mu'w - delta/2 w'Sw. Returns (objective, w) for the best feasible assignment."""
    S = np.asarray(S, float)
    n = len(S)
    lower = np.zeros(n) if lower is None else np.asarray(lower, float)
    upper = np.ones(n) if upper is None else np.asarray(upper, float)
    best = None
    for state in itertools.product((0, 1, 2), repeat=n):
        free = [i for i in range(n) if state[i] == 1]
        fixed = np.array([lower[i] if state[i] == 0 else upper[i] if state[i] == 2 else 0.0 for i in range(n)])
        if free:
            rows = [np.ones(len(free))]
            rhs = [1 - fixed.sum()]
            if target is not None:
                rows.append(mu[free]); rhs.append(target - fixed @ mu)
            k = len(rows)
            if delta is None:
                Hm, lin = 2 * S[np.ix_(free, free)], 2 * S[np.ix_(free, range(n))] @ fixed
            else:
                Hm, lin = delta * S[np.ix_(free, free)], delta * S[np.ix_(free, range(n))] @ fixed - mu[free]
            K = np.block([[Hm, np.array(rows).T], [np.array(rows), np.zeros((k, k))]])
            try:
                sol = np.linalg.solve(K, np.r_[-lin, rhs])
            except np.linalg.LinAlgError:
                continue
            w = fixed.copy()
            w[free] = sol[: len(free)]
        else:
            w = fixed
        if np.any(w < lower - 1e-10) or np.any(w > upper + 1e-10) or abs(w.sum() - 1) > 1e-9:
            continue
        if target is not None and abs(w @ mu - target) > 1e-9:
            continue
        obj = float(w @ S @ w) if delta is None else -float(mu @ w - delta / 2 * w @ S @ w)
        if best is None or obj < best[0] - 1e-15:
            best = (obj, w)
    return best


def max_return_at_vol(mu, S, max_vol, lower=None, upper=None, iters=200):
    """Most expected return with volatility at most max_vol, bounds and budget: bisection on delta over the
    enumerated utility optimum (the volatility of the utility optimum falls as delta rises). None if infeasible."""
    n = len(S)
    lower = np.zeros(n) if lower is None else lower
    upper = np.ones(n) if upper is None else upper
    minvar = enumerate_box(S, lower=lower, upper=upper)
    if minvar is None or np.sqrt(minvar[0]) > max_vol + 1e-12:
        return None
    lp = linprog(-mu, A_eq=np.ones((1, n)), b_eq=[1.0], bounds=list(zip(lower, upper)), method="highs")
    w_lp = lp.x
    if np.sqrt(w_lp @ S @ w_lp) <= max_vol:
        return w_lp
    lo, hi = 1e-6, 1e6                     # vol(lo) > max_vol, vol(hi) < max_vol
    for _ in range(iters):
        mid = np.sqrt(lo * hi)
        w = enumerate_box(S, mu, lower, upper, delta=mid)[1]
        if np.sqrt(w @ S @ w) > max_vol:
            lo = mid
        else:
            hi = mid
    return enumerate_box(S, mu, lower, upper, delta=hi)[1]


# --------------------------------------------------------------------------------------------- max Sharpe
def max_sharpe_box(mu, S, rf, upper=None):
    """Long-only (optionally capped) maximum Sharpe by enumerating which assets are at zero, at the cap or free; on
    the free set the tangency condition S w = k (mu - rf) + (multiplier) holds. Uses the y-transform:
    min y'Sy s.t. (mu - rf)'y = 1, 0 <= y <= upper * 1'y, then w = y / 1'y."""
    n = len(mu)
    e = mu - rf
    upper = np.ones(n) if upper is None else np.full(n, upper) if np.isscalar(upper) else upper
    # QP in y with homogeneous constraints: G y <= 0 for -y <= 0 and y_i - u_i 1'y <= 0
    G = np.vstack([-np.eye(n), np.eye(n) - np.outer(upper, np.ones(n))])
    y = qp_active_set(2 * S, np.zeros(n), e[None, :], np.array([1.0]), G, np.zeros(2 * n))
    if y is None:
        return None
    return y / y.sum()


def sharpe(w, mu, S, rf):
    return float((w @ mu - rf) / np.sqrt(w @ S @ w))


# --------------------------------------------------------------------------------------- risk contributions
def risk_contributions(w, S):
    w = np.asarray(w, float)
    Sw = S @ w
    vol = np.sqrt(w @ Sw)
    return Sw / vol, w * Sw / vol, w * Sw / (w @ Sw)


def erc(S, budgets=None, tol=1e-14):
    """Risk budgeting by Newton's method on the strictly convex problem min 1/2 y'Sy - sum b_i ln y_i (Spinu 2013);
    w = y / sum(y). Equal risk contribution when budgets are equal."""
    n = len(S)
    b = np.full(n, 1 / n) if budgets is None else np.asarray(budgets, float)
    y = 1 / np.sqrt(np.diag(S))
    y = y / np.sqrt(y @ S @ y)
    for _ in range(200):
        g = S @ y - b / y
        H = S + np.diag(b / y ** 2)
        step = np.linalg.solve(H, g)
        t = 1.0
        while np.any(y - t * step <= 0):
            t /= 2
        y = y - t * step
        if np.linalg.norm(step) < tol:
            break
    return y / y.sum()


def hrp(cov):
    """Hierarchical risk parity as c5_definitions.md section 4 fixes it."""
    from scipy.cluster.hierarchy import leaves_list, linkage
    from scipy.spatial.distance import squareform
    S = np.asarray(cov, float)
    sd = np.sqrt(np.diag(S))
    rho = S / np.outer(sd, sd)
    dist = np.sqrt(np.clip((1 - rho) / 2, 0, None))
    np.fill_diagonal(dist, 0.0)
    order = list(leaves_list(linkage(squareform(dist, checks=False), method="single")))
    w = np.ones(len(S))
    clusters = [order]
    while clusters:
        nxt = []
        for c in clusters:
            if len(c) < 2:
                continue
            half = len(c) // 2
            left, right = c[:half], c[half:]

            def cvar(idx):
                iv = 1 / np.diag(S)[idx]
                iv = iv / iv.sum()
                return iv @ S[np.ix_(idx, idx)] @ iv
            vl, vr = cvar(left), cvar(right)
            alpha = 1 - vl / (vl + vr)
            w[left] *= alpha
            w[right] *= 1 - alpha
            nxt += [left, right]
        clusters = nxt
    return w
