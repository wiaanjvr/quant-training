import math

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
_model = pd.read_csv("cost_model.csv").set_index("ticker")
T = sorted(_model.index[_model["currency"] == "USD"])
COV = _px[T].pct_change().iloc[1:].cov() * 252
COSTS = _model.loc[T, "spread_bps"] / 2 / 1e4 + 0.0010
TARGET = pd.read_csv("target.csv").set_index("ticker")["weight"]
LOTS = pd.read_csv("lots_goldfarb.csv")
TODAY = _px.iloc[-1]
FIELDS = {"tracking_now": "number", "full_tax": "number", "full_cost": "number", "plan_tax": "number", "plan_cost": "number",
          "plan_tracking": "number", "captured": "number", "advice": "text"}
FEAS, OPT = 2e-4, 5e-6     # c5_definitions.md section 9


def _active_set(P, q, A, b, G, h, x):
    """Primal active-set method (Nocedal and Wright 16.3) for min 1/2 x'Px + q'x, Ax = b, Gx <= h, P positive definite,
    from a feasible x."""
    n = len(q)
    W = []
    for i in range(len(G)):
        if G[i] @ x >= h[i] - 1e-10 and np.linalg.matrix_rank(np.vstack([A, G[W + [i]]]), tol=1e-10) == len(A) + len(W) + 1:
            W.append(i)
    for _ in range(3000):
        C = np.vstack([A, G[W]]) if W else A
        m = len(C)
        sol = np.linalg.lstsq(np.block([[P, C.T], [C, np.zeros((m, m))]]), np.r_[-(P @ x + q), np.zeros(m)], rcond=None)[0]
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


def reference_plan(w0, target, S, costs, lot_ticker, lot_weight, lot_gain, tax_rate=0.0, cap=1.0, horizon=1.0,
                   max_turnover=None, max_trade=None, delta=4.0):
    """Exact optimum of the firm's rebalancing problem (c5_definitions.md section 9) over x = (w, buys, lot sales):
    maximise -delta/2 (w - t)'S(w - t) - (c'buys + (c_lot + rate gain)'sales) / H, by the proximal point method over exact
    active-set QPs (the Hessian is only semi-definite). Returns (w, lot sales, objective) or None if infeasible."""
    n, L = len(w0), len(lot_ticker)
    M = np.zeros((n, L))
    M[lot_ticker, np.arange(L)] = 1.0
    N = 2 * n + L
    P = np.zeros((N, N))
    P[:n, :n] = delta * S
    q = np.r_[-delta * S @ target, costs / horizon, (costs[lot_ticker] + tax_rate * lot_gain) / horizon]
    A = np.vstack([np.hstack([np.eye(n), -np.eye(n), M]), np.r_[np.ones(n), np.zeros(n + L)][None, :]])
    b = np.r_[w0, 1.0]
    capv = np.full(n, cap, dtype=float) if np.isscalar(cap) else np.asarray(cap, float)
    Z = np.zeros
    G = [np.hstack([-np.eye(n), Z((n, n + L))]), np.hstack([np.eye(n), Z((n, n + L))]), np.hstack([Z((n, n)), -np.eye(n), Z((n, L))]),
         np.hstack([Z((L, 2 * n)), -np.eye(L)]), np.hstack([Z((L, 2 * n)), np.eye(L)])]
    h = [Z(n), capv, Z(n), Z(L), lot_weight]
    if max_turnover is not None:
        G.append(np.r_[Z(n), np.ones(n + L)][None, :])
        h.append(np.array([max_turnover]))
    if max_trade is not None:
        G += [np.hstack([Z((n, n)), np.eye(n), Z((n, L))]), np.hstack([Z((n, 2 * n)), M])]
        h += [np.asarray(max_trade, float), np.asarray(max_trade, float)]
    G, h = np.vstack(G), np.concatenate(h)
    start = linprog(np.zeros(N), A_ub=G, b_ub=h, A_eq=A, b_eq=b, bounds=[(None, None)] * N, method="highs")
    if start.status != 0:
        return None
    rho = 1e-3 * np.trace(P) / N
    x = start.x
    for _ in range(5000):
        new = _active_set(P + rho * np.eye(N), q - rho * x, A, b, G, h, x)
        step = np.linalg.norm(new - x)
        x = new
        if step < 1e-13:
            break
    d = x[:n] - target
    return x[:n], x[2 * n:], float(-delta / 2 * d @ S @ d - (q[n:] @ x[n:]))


def book(lots, prices, index):
    price = prices.reindex(lots["ticker"]).to_numpy(float)
    value = lots["quantity"].to_numpy(float) * price
    V = float(value.sum())
    w0 = pd.Series(value, index=lots["ticker"].to_numpy()).groupby(level=0).sum().reindex(index).fillna(0).to_numpy() / V
    owner = np.array([list(index).index(x) for x in lots["ticker"]])
    gain = np.maximum(0.0, 1 - lots["cost"].to_numpy(float) / price)
    return V, w0, owner, value / V, gain, price


def judged(s, lots, prices, target, cov, delta, costs, rate, cap, horizon, label):
    got = s.call("tax_aware_plan", lots, prices, target, cov, delta, costs, rate, cap=cap, horizon=horizon)
    expect.true(isinstance(got, dict) and {"weights", "sales", "tax", "cost"} <= set(got),
                f"`tax_aware_plan({label})` should return a dict with 'weights', 'sales', 'tax' and 'cost'; it returned {short(got)}.")
    index = list(cov.index)
    V, w0, owner, lot_w, gain, price = book(lots, prices, index)
    w = got["weights"]
    expect.true(isinstance(w, pd.Series) and list(w.index) == index,
                f"`tax_aware_plan({label})['weights']` should be a Series indexed like cov; it is {short(w)}.")
    w = w.to_numpy(float)
    expect.true(w.min() >= -FEAS and w.max() <= cap + FEAS and abs(w.sum() - 1) <= FEAS,
                f"`tax_aware_plan({label})['weights']` breaks a rule: {w.min():.2e} to {w.max():.5f}, sum {w.sum():.6f}.")
    sales = got["sales"]
    expect.true(isinstance(sales, pd.DataFrame) and {"ticker", "acquired", "quantity"} <= set(sales.columns),
                f"`tax_aware_plan({label})['sales']` should be a DataFrame with ticker, acquired and quantity; it is {short(sales)}.")
    key = {(t, str(a)): k for k, (t, a) in enumerate(zip(lots["ticker"], lots["acquired"]))}
    sold = np.zeros(len(lots))
    for row in sales.itertuples():
        k = key.get((row.ticker, str(row.acquired)))
        expect.true(k is not None, f"`tax_aware_plan({label})['sales']` sells from a lot the account does not hold: {row.ticker} acquired {row.acquired}.")
        sold[k] += float(row.quantity)
    held = lots["quantity"].to_numpy(float)
    over = sold - held
    expect.true(sold.min() >= -1e-9 and over.max() <= FEAS * V / price.max(),
                f"`tax_aware_plan({label})['sales']` sells more shares from a lot than it holds, or a negative quantity.")
    by_share = np.zeros(len(index))
    np.add.at(by_share, owner, sold * price / V)
    gap = np.abs(by_share - np.maximum(w0 - w, 0)).max()
    expect.true(gap <= FEAS, f"`tax_aware_plan({label})`: the lots sold do not add up to each share's reduction (off by "
                f"{gap:.2e} of the account in one share). A share's sales must equal how far its weight falls.")
    tax = rate * float(np.sum(np.maximum(0.0, price - lots["cost"].to_numpy(float)) * sold))
    expect.close(float(got["tax"]), tax, rel=1e-6, tol=1.0, what=f"tax_aware_plan({label})['tax'] (from the lots you sold)")
    t, c = (x.reindex(index).fillna(0).to_numpy(float) for x in (target, costs))
    expect.close(float(got["cost"]), float(c @ np.abs(w - w0) * V), rel=1e-6, tol=1.0, what=f"tax_aware_plan({label})['cost']")
    S = cov.loc[index, index].to_numpy(float)
    ref = reference_plan(w0, t, S, c, owner, lot_w, gain, tax_rate=rate, cap=cap, horizon=horizon, delta=delta)
    d = w - t
    mine = float(-delta / 2 * d @ S @ d - (c @ np.abs(w - w0) + tax / V) / horizon)
    expect.true(mine >= ref[2] - OPT, f"`tax_aware_plan({label})`: objective {mine:.8f} with the tax your sales realise, but "
                f"a plan meeting the rules reaches {ref[2]:.8f}. Check which lots are sold: each lot's tax is its own.")
    return got, ref


@check("The Goldfarbs' plan", concept="opt.tax_aware",
       feedback="Make every lot a sale variable with its own cost, the share's one-way cost plus rate x max(0, 1 - cost / "
       "price), between zero and the lot's weight; buys per share; w = w0 + buy - M sell; the budget, zero floor and cap.")
def goldfarb(s):
    judged(s, LOTS, TODAY, TARGET, COV, 4.0, COSTS, 0.20, 0.10, 1.0, "lots, prices, target, cov, 4.0, costs, 0.20, cap=0.10")


@check("FINDINGS: the full move and the plan", concept="opt.cost_aware_objective",
       feedback="The full move sells each share down to its target from its highest-cost lots first; the plan's figures are "
       "your function's own on the Goldfarbs; captured is (after - now) / (0 - now).")
def findings(s):
    found = s.findings(FIELDS)
    index = T
    V, w0, owner, lot_w, gain, price = book(LOTS, TODAY, index)
    t = TARGET.reindex(index).fillna(0).to_numpy(float)
    S = COV.to_numpy(float)
    c = COSTS.reindex(index).to_numpy(float)
    now = float(-2 * (w0 - t) @ S @ (w0 - t))
    full_tax = 0.0
    for i, ticker in enumerate(index):
        need = max(0.0, w0[i] - t[i]) * V
        mine = LOTS[LOTS["ticker"] == ticker].sort_values("cost", ascending=False)
        for lot in mine.itertuples():
            v = min(need, lot.quantity * TODAY[ticker])
            full_tax += 0.20 * max(0.0, TODAY[ticker] - lot.cost) * v / TODAY[ticker]
            need -= v
    expect.close(found["tracking_now"], now, rel=1e-9, what='FINDINGS["tracking_now"]')
    expect.close(found["full_tax"], full_tax, rel=1e-6, what='FINDINGS["full_tax"]')
    expect.close(found["full_cost"], float(c @ np.abs(t - w0) * V), rel=1e-6, what='FINDINGS["full_cost"]')
    ref = reference_plan(w0, t, S, c, owner, lot_w, gain, tax_rate=0.20, cap=0.10)
    d = ref[0] - t
    ref_tax, ref_tracking = 0.20 * float(gain @ ref[1]) * V, float(-2 * d @ S @ d)
    own = s.call("tax_aware_plan", LOTS, TODAY, TARGET, COV, 4.0, COSTS, 0.20, cap=0.10)
    dw = own["weights"].reindex(index).to_numpy(float) - t
    own_tracking = float(-2 * dw @ S @ dw)
    expect.close(found["plan_tax"], float(own["tax"]), rel=1e-6, what='FINDINGS["plan_tax"] (your plan\'s tax)')
    expect.close(found["plan_cost"], float(own["cost"]), rel=1e-6, what='FINDINGS["plan_cost"] (your plan\'s cost)')
    expect.close(found["plan_tracking"], own_tracking, rel=1e-6, what='FINDINGS["plan_tracking"] (your plan\'s tracking utility)')
    expect.close(found["plan_tax"], ref_tax, rel=2e-3, what='FINDINGS["plan_tax"]')
    expect.close(found["plan_tracking"], ref_tracking, rel=2e-3, what='FINDINGS["plan_tracking"]')
    expect.close(found["captured"], (own_tracking - now) / (0 - now), tol=1e-6, what='FINDINGS["captured"]')


@check("A loss lot goes before a gain lot", category="edge", concept="opt.tax_aware",
       feedback="Each lot is its own decision: a lot standing at a loss costs no tax to sell, so when a share must be cut the "
       "plan should draw on it before a lot with a gain.")
def loss_first(s):
    names = ["A", "B", "C"]
    cov = pd.DataFrame([[0.04, 0.01, 0.01], [0.01, 0.03, 0.01], [0.01, 0.01, 0.05]], index=names, columns=names)
    prices = pd.Series({"A": 100.0, "B": 50.0, "C": 80.0})
    lots = pd.DataFrame({"ticker": ["A", "A", "B", "C"], "acquired": ["2020-01-02", "2024-01-02", "2022-01-03", "2022-01-03"],
                         "quantity": [3000, 1500, 2000, 1500], "cost": [50.0, 120.0, 45.0, 70.0]})
    target = pd.Series({"A": 0.5, "B": 0.25, "C": 0.25})
    costs = pd.Series({"A": 0.0012, "B": 0.0012, "C": 0.0012})
    got, ref = judged(s, lots, prices, target, cov, 4.0, costs, 0.2, 0.5, 1.0, "three shares, one of them over the cap")
    old = got["sales"][(got["sales"]["ticker"] == "A") & (got["sales"]["acquired"].astype(str) == "2020-01-02")]
    expect.true(len(old) == 0 or float(old["quantity"].sum()) < 1.0,
                "The plan sells A's 2020 lot, bought at 50 and taxed on every share, while its 2024 lot, bought at 120 and "
                "standing at a loss, could have covered the whole sale at no tax.")
    expect.close(float(got["tax"]), 0.0, tol=1.0, what="tax_aware_plan(three shares)['tax']")


@check("At a tax rate of zero, only costs remain", category="edge", concept="opt.cost_aware_objective",
       feedback="With no tax the lots no longer matter and the plan is the Implement's cost-aware plan.")
def no_tax(s):
    judged(s, LOTS, TODAY, TARGET, COV, 4.0, COSTS, 0.0, 0.10, 1.0, "..., tax_rate=0.0, cap=0.10")


def random_case(seed, n=7, lots_per=3):
    rng = np.random.default_rng(seed)
    names = [f"Q{i}" for i in range(n)]
    x = rng.normal(0, 0.011, (400, n)) + rng.normal(0, 0.007, (400, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    prices = pd.Series(rng.uniform(20, 120, n), index=names)
    rows = []
    for i in range(4):
        for k in range(lots_per):
            rows.append((names[i], f"202{3 + k}-0{k + 2}-1{i}", int(rng.integers(200, 2000)), round(float(prices.iloc[i] * rng.uniform(0.6, 1.3)), 2)))
    lots = pd.DataFrame(rows, columns=["ticker", "acquired", "quantity", "cost"])
    target = pd.Series(1.0 / (n - 2), index=names[2:])
    costs = pd.Series(rng.uniform(0.0008, 0.003, n), index=names)
    return lots, prices, target, cov, costs


@check("Inputs are left unchanged", category="quality", concept="opt.tax_aware",
       feedback="Work on copies: never edit the caller's lots, prices, target, covariance or costs.")
def no_mutation(s):
    s.expect_no_mutation("tax_aware_plan", LOTS.copy(), TODAY.copy(), TARGET.copy(), COV.copy(), 4.0, COSTS.copy(), 0.2, 0.10)


@check("Hidden check", hidden=True, category="numerical", concept="opt.tax_aware",
       feedback="A hidden account with gains and losses spread across several lots per share, a different rate, horizon and "
       "cap, and labels in another order. The best plan sells the lots that cost least in tax first, and its sales must add "
       "up to each share's reduction.")
def hidden_lots(s):
    lots, prices, target, cov, costs = random_case(20261207)
    judged(s, lots.sample(frac=1.0, random_state=2).reset_index(drop=True), prices.iloc[::-1], target, cov, 5.0,
           costs.iloc[::-1], 0.28, 0.35, 2.0, "hidden account")


@check("Hidden check", hidden=True, category="edge", concept="opt.cost_aware_objective",
       feedback="A hidden account that already meets its mandate and sits close to its target, with dear trading: no trade "
       "pays, so nothing is sold and the sales table has no rows (but still its columns).")
def hidden_no_trade(s):
    lots, prices, target, cov, costs = random_case(20261208, n=4, lots_per=2)
    value = lots["quantity"] * prices.reindex(lots["ticker"]).to_numpy()
    current = value.groupby(lots["ticker"]).sum() / value.sum()
    got, ref = judged(s, lots, prices, current * 0.98 + 0.02 / 4, cov, 4.0, costs * 20, 0.2, 1.0, 1.0, "hidden account")
    sold = float((got["sales"]["quantity"] * prices.reindex(got["sales"]["ticker"]).to_numpy()).sum()) if len(got["sales"]) else 0.0
    expect.true(sold <= FEAS * float(value.sum()), "Nothing should be sold when no trade pays for itself.")


@check("Hidden check", hidden=True, category="edge", concept="opt.tax_aware",
       feedback="A hidden account whose cap is too small for its universe to be fully invested: raise ValueError beginning "
       "\"infeasible\".")
def hidden_infeasible(s):
    lots, prices, target, cov, costs = random_case(20261209)
    err = expect.raises(ValueError, s.fn("tax_aware_plan"), lots, prices, target, cov, 4.0, costs, 0.2, cap=0.1,
                        what="tax_aware_plan(hidden account)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")
