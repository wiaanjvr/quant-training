"""Shared inputs and reference solvers for C5.6, C5.7, C5.8 and C5.P1 (docs/briefs/c5_definitions.md, sections 8 to 11).

Run every script in this folder with the sandbox interpreter (backend/sandbox/.venv/bin/python). The reference solvers
are independent of cvxpy: exact active-set quadratic programmes (c5a's `qp_active_set`), a fixed point over exact QPs
for the ellipsoidal robust problem, scipy's linprog (HiGHS) for linear programmes and for Frank-Wolfe optimality
certificates, and SLSQP polished by an exact active-set solve. cvxpy appears only in cross-checks.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq, linprog, minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "c5a"))
from c5_common import D, ROOT, curves, qp_active_set  # noqa: E402

LESSONS = ROOT / "content/lessons/C5"
AS_OF = pd.Timestamp("2026-10-30")
DELTA = 4.0             # the firm's default client risk aversion in C5.6 and C5.7
CAP = 0.10              # the US equity sleeve's position limit
WINDOW = 252            # C5.6's estimation window, in daily returns
COMMISSION = 0.0010     # C1.3's commission, 10 bps of the value traded, per side (its minimum ignored)


# ---------------------------------------------------------------------------------------------------- data
def securities():
    return pd.read_csv(D / "market/securities.csv").set_index("ticker")


def local_closes():
    return pd.read_csv(D / "market/prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")


def usd_tickers():
    sec = securities()
    return sorted(sec.index[sec.currency == "USD"])


def usd_returns():
    """Daily simple returns of the 24 USD-listed shares (base USD, no conversion), 2023-11-02 to 2026-10-30."""
    return local_closes()[usd_tickers()].pct_change().iloc[1:]


def quarter_ends(index, window=WINDOW):
    """The last date of each calendar quarter in `index` with at least `window` returns up to and including it.
    A quarter counts only if its last date is the last business day of the calendar quarter (a complete quarter)."""
    index = pd.DatetimeIndex(index)
    s = pd.Series(index, index=index)
    last = s.groupby([index.year, index.quarter]).max()
    out = []
    for d in last:
        complete = d == (d + pd.offsets.BQuarterEnd(0))
        if complete and index.get_loc(d) + 1 >= window:
            out.append(d)
    return out


def usd_market():
    """The 60 shares in USD (closes x same-day usd_per_unit) and FY2025 shares_m: C5.5's market."""
    sec = securities()
    px = local_closes()
    fx = pd.read_csv(D / "market/fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
    fx["USD"] = 1.0
    usd = px * fx[sec.loc[px.columns, "currency"]].to_numpy()
    f = pd.read_csv(D / "market/fundamentals.csv")
    shares = f[f.fiscal_year == 2025].set_index("ticker")["shares_m"].reindex(usd.columns)
    return usd, shares


def usd_3m():
    c = curves()
    return c[(c.currency == "USD") & (c.tenor == "3M")].set_index("date")["yield"]


def equilibrium_at(date, usd, shares, window=WINDOW, erp=0.05):
    """Point-in-time equilibrium total expected returns at `date` (c5_definitions section 8): the 60-share USD market
    with weights FY2025 shares_m x USD close on `date`, covariance of the `window` daily USD returns ending on `date`,
    delta = ERP / market variance, pi = delta Sigma w_mkt, total = USD 3M yield on `date` + pi."""
    r = usd.pct_change().iloc[1:].loc[:date].iloc[-window:]
    S = r.cov().to_numpy() * 252
    cap = (usd.loc[date] * shares).to_numpy()
    w = cap / cap.sum()
    delta = erp / (w @ S @ w)
    pi = delta * S @ w
    return pd.Series(pi, index=usd.columns) + float(usd_3m().loc[date])


# ------------------------------------------------------------------------------------------- estimation
def estimates(window_returns):
    """Historical (deliberately naive) annual inputs: mean x 252 and sample covariance (ddof=1) x 252."""
    return window_returns.mean() * 252, window_returns.cov() * 252


def standard_errors(window_returns):
    """Standard error of each annualised mean: annual volatility over the square root of the years (B4.3)."""
    years = len(window_returns) / 252
    return window_returns.std() * np.sqrt(252) / np.sqrt(years)


def shrink_means(mu, se, prior, prior_sd):
    """B4.11's normal-normal posterior mean, asset by asset: B = se^2 / (se^2 + tau^2), m = B prior + (1 - B) mu."""
    B = se ** 2 / (se ** 2 + prior_sd ** 2)
    return B * prior + (1 - B) * mu


def constant_correlation_target(S):
    S = np.asarray(S, float)
    n = len(S)
    sd = np.sqrt(np.diag(S))
    R = S / np.outer(sd, sd)
    rbar = (R.sum() - n) / (n * (n - 1))
    F = rbar * np.outer(sd, sd)
    np.fill_diagonal(F, np.diag(S))
    return F


def shrink_covariance(S, intensity):
    return (1 - intensity) * np.asarray(S, float) + intensity * constant_correlation_target(S)


# ---------------------------------------------------------------------------------------------- optimisers
def capped_box(n, cap):
    """G, h for 0 <= w <= cap; A, b for the budget."""
    G = np.vstack([-np.eye(n), np.eye(n)])
    h = np.r_[np.zeros(n), np.full(n, cap)]
    return np.ones((1, n)), np.array([1.0]), G, h


def utility_qp(mu, S, delta=DELTA, cap=CAP, extra_P=None):
    """Exact argmax mu'w - delta/2 w'Sw (- 1/2 w' extra_P w) s.t. 1'w = 1, 0 <= w <= cap, by the active-set method."""
    mu = np.asarray(mu, float)
    S = np.asarray(S, float)
    n = len(mu)
    P = delta * S + (0 if extra_P is None else extra_P)
    A, b, G, h = capped_box(n, cap)
    x = qp_active_set(P, -mu, A, b, G, h)
    return np.clip(x, 0, cap)


def robust_objective(w, mu, S, se, delta, kappa):
    return float(w @ mu - kappa * np.linalg.norm(se * w) - delta / 2 * w @ S @ w)


def robust_qp(mu, S, se, delta=DELTA, kappa=1.0, cap=CAP):
    """Exact argmax mu'w - kappa ||se * w|| - delta/2 w'Sw over the capped simplex (the ellipsoidal worst case with
    independent errors). The optimum also maximises the QP with penalty kappa/(2 s) w' diag(se^2) w at s = ||se * w*||,
    so s solves s = ||se * w_QP(s)||: a root found by brentq over exact QPs."""
    mu, S, se = (np.asarray(x, float) for x in (mu, S, se))
    if kappa == 0:
        return utility_qp(mu, S, delta, cap)
    D2 = np.diag(se ** 2)

    def w_of(s):
        return utility_qp(mu, S, delta, cap, extra_P=kappa / s * D2)

    def g(s):
        return np.linalg.norm(se * w_of(s)) - s

    n = len(mu)
    A, b, G, h = capped_box(n, cap)
    calm = qp_active_set(2 * D2, np.zeros(n), A, b, G, h)          # least ||se * w|| allowed: g >= 0 there
    lo = float(np.linalg.norm(se * calm))
    hi = float(np.linalg.norm(se * utility_qp(mu, S, delta, cap)))  # no penalty: the largest ||se * w||, g <= 0
    if hi - lo < 1e-14:
        return w_of(hi)
    s = brentq(g, lo, hi, xtol=1e-15, rtol=1e-15, maxiter=500)
    return w_of(s)


def bootstrap_rows(n, rng):
    return rng.integers(0, n, n)


# ----------------------------------------------------------------------------------------- cost model, lots
def cost_model():
    """The firm's cost table for the 60 shares, from v1/environments/liquidity_crisis (c5_definitions section 9):
    normal spread = median quoted spread over its bull and calm days, crisis spread = median over its bear days; normal
    and crisis volume likewise (shares a day); one-way cost = half the spread + the 10 bp commission."""
    p = pd.read_parquet(D / "environments/liquidity_crisis_prices.parquet")
    m = pd.read_csv(D / "environments/liquidity_crisis_market.csv")
    p = p.merge(m[["date", "regime"]], on="date")
    normal = p[p.regime.isin(["bull", "calm"])].groupby("ticker")
    crisis = p[p.regime == "bear"].groupby("ticker")
    sec = securities()
    out = pd.DataFrame({
        "currency": sec["currency"],
        "spread_bps": normal["spread_bps"].median().round(1),
        "crisis_spread_bps": crisis["spread_bps"].median().round(1),
        "volume": normal["volume"].median().round(0).astype(int),
        "crisis_volume": crisis["volume"].median().round(0).astype(int),
    })
    out.index.name = "ticker"
    return out


def one_way_cost(spread_bps, commission=COMMISSION):
    return np.asarray(spread_bps, float) / 2 / 1e4 + commission


def fifo_lots(transactions, account):
    """Open tax lots of an account from its BUY and SELL history, past sales matched first in, first out (the firm's
    record-keeping convention): ticker, acquired, quantity, cost (per share, the purchase price)."""
    x = transactions[(transactions.account_id == account) & transactions.type.isin(["BUY", "SELL"])]
    lots: dict[str, list] = {}
    for row in x.itertuples():
        book = lots.setdefault(row.ticker, [])
        if row.type == "BUY":
            book.append([row.date, float(row.quantity), float(row.price)])
        else:
            q = float(row.quantity)
            while q > 1e-9:
                if book[0][1] <= q + 1e-9:
                    q -= book[0][1]
                    book.pop(0)
                else:
                    book[0][1] -= q
                    q = 0.0
    rows = [(t, d, q, c) for t, book in lots.items() for d, q, c in book if q > 1e-9]
    out = pd.DataFrame(rows, columns=["ticker", "acquired", "quantity", "cost"])
    if (out["quantity"] % 1 == 0).all():
        out["quantity"] = out["quantity"].astype(int)
    return out.sort_values(["ticker", "acquired"]).reset_index(drop=True)


# --------------------------------------------------------------------------------- the rebalancing problem
def qp_psd(P, q, A, b, G, h, x0=None, rho=None, tol=1e-13, max_iter=5000):
    """min 1/2 x'Px + q'x s.t. Ax = b, Gx <= h with P only positive SEMI-definite, by the proximal point method:
    x_{k+1} = argmin f(x) + rho/2 ||x - x_k||^2, each step an exact strictly convex QP (active-set method). Converges
    to an optimum; on a polyhedral problem the steps shrink geometrically."""
    n = P.shape[0]
    if rho is None:
        rho = max(1e-3 * np.trace(P) / n, 1e-6)
    x = qp_active_set(P + rho * np.eye(n), q, A, b, G, h) if x0 is None else np.asarray(x0, float)
    if x is None:
        return None
    for _ in range(max_iter):
        new = qp_active_set(P + rho * np.eye(n), q - rho * x, A, b, G, h, x0=x)
        step = np.linalg.norm(new - x)
        x = new
        if step < tol:
            break
    return x


def frank_wolfe_gap(grad, x, A_eq, b_eq, A_ub, b_ub, bounds):
    """g'x - min_y g'y over the feasible polyhedron: an upper bound on f(x) - f* for convex f (a certificate)."""
    lp = linprog(grad, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
    return float(grad @ x - lp.fun)


def c57_target():
    """The committee's target for the US sleeve: C5.6's shrunk recommendation for 2026-09-30 (equilibrium prior,
    tau 0.02, constant-correlation shrinkage 0.5, delta 4, 10% cap), weights below 1e-9 set to zero."""
    r = usd_returns()
    T = list(r.columns)
    q = quarter_ends(r.index)[-1]
    pri = pd.read_csv(LESSONS / "C5.6/files/equilibrium_quarterly.csv", parse_dates=["date"]).pivot(
        index="date", columns="ticker", values="expected_return")[T]
    win = r.loc[:q].iloc[-252:]
    mu, S = estimates(win)
    se = standard_errors(win)
    w = utility_qp(shrink_means(mu, se, pri.loc[q], 0.02).to_numpy(), shrink_covariance(S.to_numpy(), 0.5))
    w[w < 1e-9] = 0.0
    return pd.Series(w / w.sum(), index=T)


def rebalance_qp(w0, target, S, costs, lots=None, tax_rate=0.0, cap=1.0, horizon=1.0, max_turnover=None, max_trade=None):
    """The C5.7 problem (c5_definitions.md section 9), exactly: maximise
    -delta/2 (w - t)'S(w - t) - (sum c|w - w0| + tax / V) / H, with delta folded into S by the caller (pass delta * S / 4
    for another delta; here delta = 4 is implicit in P = 4 S),
    subject to 1'w = 1, 0 <= w <= cap (scalar or array), sum |w - w0| <= max_turnover, |w_i - w0_i| <= max_trade_i (weights).
    `lots`: arrays (ticker index, lot weight, gain fraction max(0, 1 - cost / price)); without lots, sales are untaxed.
    Variables x = (w, b, s): w - b + M s = w0, s per lot (or per ticker without lots). Returns (w, s, objective) or None."""
    S = np.asarray(S, float)
    n = len(w0)
    w0 = np.asarray(w0, float)
    t = np.asarray(target, float)
    c = np.asarray(costs, float)
    if lots is None:
        idx, lw, g = np.arange(n), np.maximum(w0, 0), np.zeros(n)
    else:
        idx, lw, g = (np.asarray(a) for a in lots)
    L = len(idx)
    M = np.zeros((n, L))
    M[idx, np.arange(L)] = 1.0
    N = 2 * n + L
    P = np.zeros((N, N))
    P[:n, :n] = 4.0 * S
    q = np.zeros(N)
    q[:n] = -4.0 * S @ t
    q[n:2 * n] = c / horizon
    q[2 * n:] = (c[idx] + tax_rate * g) / horizon
    A = np.zeros((n + 1, N))
    A[:n, :n] = np.eye(n)
    A[:n, n:2 * n] = -np.eye(n)
    A[:n, 2 * n:] = M
    A[n, :n] = 1.0
    b = np.r_[w0, 1.0]
    capv = np.full(n, cap) if np.isscalar(cap) else np.asarray(cap, float)
    G = [np.hstack([-np.eye(n), np.zeros((n, n + L))]), np.hstack([np.eye(n), np.zeros((n, n + L))]),
         np.hstack([np.zeros((n, n)), -np.eye(n), np.zeros((n, L))]),
         np.hstack([np.zeros((L, 2 * n)), -np.eye(L)]), np.hstack([np.zeros((L, 2 * n)), np.eye(L)])]
    h = [np.zeros(n), capv, np.zeros(n), np.zeros(L), lw]
    if max_turnover is not None:
        G.append(np.r_[np.zeros(n), np.ones(n + L)][None, :])
        h.append(np.array([max_turnover]))
    if max_trade is not None:
        mt = np.asarray(max_trade, float)
        G.append(np.hstack([np.zeros((n, n)), np.eye(n), np.zeros((n, L))]))
        h.append(mt)
        G.append(np.hstack([np.zeros((n, 2 * n)), M]))
        h.append(mt)
    G = np.vstack(G)
    h = np.concatenate(h)
    feas = linprog(np.zeros(N), A_ub=G, b_ub=h, A_eq=A, b_eq=b, bounds=[(None, None)] * N, method="highs")
    if feas.status != 0:
        return None
    x = qp_psd(P, q, A, b, G, h)
    gap = frank_wolfe_gap(P @ x + q, x, A, b, G, h, [(None, None)] * N)
    assert gap < 1e-10, f"reference not certified: gap {gap}"
    obj = -(0.5 * x @ P @ x + q @ x) - 2.0 * t @ S @ t       # = U_T(w) - (costs + tax / V) / H
    return x[:n], x[2 * n:], float(obj)


# ------------------------------------------------------------------------------------------ rebalancing paths
def block_paths(R, n_paths, rng, block=21):
    """Circular block bootstrap paths (C4.5, B4.9): ceil(n / block) starts per path, rows (start + 0..block-1) mod n,
    concatenated and cut to n. Returns an array (paths, n, assets)."""
    n = len(R)
    k = -(-n // block)
    starts = rng.integers(0, n, (n_paths, k))
    pos = ((starts[:, :, None] + np.arange(block)) % n).reshape(n_paths, -1)[:, :n]
    return R[pos]


def simulate_paths(paths, t, policy, cost_bps, ends_mask):
    """The C5.8 policy simulation (c5_definitions.md section 10) on many paths at once. paths (P, n, a); t (a,);
    ends_mask (n,) True on the last date of each calendar period. Returns gross, net, turnover, each (P, n)."""
    P, n, a = paths.shape
    w = np.zeros((P, a))
    pending = np.tile(t, (P, 1))
    has = np.ones(P, bool)
    gross, net, turn = np.zeros((P, n)), np.zeros((P, n)), np.zeros((P, n))
    cost = cost_bps / 1e4
    for i in range(n):
        if has.any():
            turn[has, i] = np.abs(pending[has] - w[has]).sum(axis=1)
            w[has] = pending[has]
        r = paths[:, i, :]
        gross[:, i] = (w * r).sum(axis=1)
        net[:, i] = gross[:, i] - turn[:, i] * cost
        w = w * (1 + r) / (1 + net[:, i])[:, None]
        has = np.zeros(P, bool)
        if i == n - 1:
            break
        if policy["kind"] == "calendar":
            if ends_mask[i]:
                has[:] = True
                pending = np.tile(t, (P, 1))
        else:
            share = w / w.sum(axis=1, keepdims=True)
            dev = np.abs(share - t).max(axis=1)
            has = dev > policy["band"]
            if has.any():
                if policy["to"] == "target":
                    pending = np.tile(t, (P, 1))
                else:
                    pending = t + (share - t) * (policy["band"] / np.where(has, dev, 1.0))[:, None]
    return gross, net, turn


def path_measures(paths, t, gross, net, turn, delta=4.0):
    daily = paths @ t
    cost = (gross[:, 1:] - net[:, 1:]).mean(axis=1) * 252
    te = (gross - daily).std(axis=1, ddof=1) * np.sqrt(252)
    return cost, te, cost + delta / 2 * te ** 2


# ------------------------------------------------------------------------------------------- the engine (P1)
def book_of(transactions, account, prices):
    """C5.P1's book: FIFO lots, cash (every transaction's amount summed), the latest prices of the held shares."""
    lots = fifo_lots(transactions, account)
    rows = transactions[transactions.account_id == account]
    cash = float(rows.amount.sum())
    px = prices.reindex(sorted(set(lots.ticker)))
    value = float((lots.quantity * px[lots.ticker].to_numpy()).sum() + cash)
    return {"account": account, "currency": rows.currency.iloc[0], "lots": lots, "cash": cash, "prices": px, "value": value}


def engine_lp(book, mandate, sec, costs):
    """The engine's linear programme (c5_definitions.md section 11): minimise spreads, commission and tax, in the account's
    currency, subject to the mandate after trading. Universe: shares held or named by the target; buys only there and
    never in an excluded share. Returns a dict (universe, w0, w, cash, buys, lot sales, total) or None if infeasible."""
    lots = book["lots"]
    target = mandate.get("target", {})
    universe = sorted(set(lots.ticker) | set(target))
    n, L = len(universe), len(lots)
    prices = book["prices"].reindex(universe)
    V = book["value"]
    price_of_lot = prices[lots.ticker].to_numpy(float)
    lot_w = lots.quantity.to_numpy(float) * price_of_lot / V
    owner = np.array([universe.index(t) for t in lots.ticker], dtype=int)
    M = np.zeros((n, L))
    M[owner, np.arange(L)] = 1.0
    w0 = M @ lot_w
    c0 = book["cash"] / V
    cost = costs.reindex(universe).to_numpy(float)
    gain = np.maximum(0.0, 1 - lots.cost.to_numpy(float) / price_of_lot)
    rate = mandate.get("tax_rate", 0.0)
    excluded = set(mandate.get("exclude", []))
    # x = (b, s); w = w0 + b - M s; cash = c0 + 1's - 1'b - cost'b - cost[owner]'s
    obj = V * np.r_[cost, cost[owner] + rate * gain]
    Wb, Ws = np.eye(n), -M                       # w = w0 + Wb b + Ws s
    cb, cs = -(1 + cost), 1 - cost[owner]        # cash = c0 + cb'b + cs's
    rows, rhs = [], []

    def le(row_b, row_s, limit):
        rows.append(np.r_[row_b, row_s])
        rhs.append(limit)
    for i, t in enumerate(universe):
        cap = 0.0 if t in excluded else mandate.get("max_position", 1.0)
        le(Wb[i], Ws[i], cap - w0[i])
        if "target" in mandate:
            le(Wb[i], Ws[i], target.get(t, 0.0) + mandate["band"] - w0[i])
            le(-Wb[i], -Ws[i], -(target.get(t, 0.0) - mandate["band"] - w0[i]))
    if "max_sector" in mandate:
        for k in sorted(set(sec.loc[universe, "sector"])):
            mask = (sec.loc[universe, "sector"] == k).to_numpy(float)
            le(mask @ Wb, mask @ Ws, mandate["max_sector"] - mask @ w0)
    if "cash" in mandate:
        lo, hi = mandate["cash"]
        le(cb, cs, hi - c0)
        le(-cb, -cs, -(lo - c0))
    if "beta" in mandate:
        beta = sec.loc[universe, "beta"].to_numpy(float)
        lo, hi = mandate["beta"]
        le(beta @ Wb, beta @ Ws, hi - beta @ w0)
        le(-(beta @ Wb), -(beta @ Ws), -(lo - beta @ w0))
    bounds = [(0.0, 0.0 if t in excluded else None) for t in universe] + [(0.0, x) for x in lot_w]
    res = linprog(obj, A_ub=np.array(rows), b_ub=np.array(rhs), bounds=bounds, method="highs")
    if res.status == 2:
        return None
    assert res.status == 0, res.message
    b, s = res.x[:n], res.x[n:]
    w = w0 + b - M @ s
    return {"universe": universe, "w0": w0, "w": w, "cash": c0 + cb @ b + cs @ s, "buys": b, "sales": s, "total": float(res.fun),
            "tax": float(V * rate * gain @ s), "cost": float(V * (cost @ b + cost[owner] @ s)), "V": V, "gain": gain, "owner": owner}
