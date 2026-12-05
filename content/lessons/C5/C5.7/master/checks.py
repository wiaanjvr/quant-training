import math

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
_model = pd.read_csv("cost_model.csv").set_index("ticker")
T = sorted(_model.index[_model["currency"] == "USD"])
COV = _px[T].pct_change().iloc[1:].cov() * 252
TODAY = _px.iloc[-1][T]
NORMAL = _model.loc[T, "spread_bps"] / 2 / 1e4 + 0.0010
CRISIS = _model.loc[T, "crisis_spread_bps"] / 2 / 1e4 + 0.0010
NORMAL_LIMIT = 0.2 * _model.loc[T, "volume"] * TODAY
CRISIS_LIMIT = 0.2 * _model.loc[T, "crisis_volume"] * TODAY
TARGET = pd.read_csv("target.csv").set_index("ticker")["weight"]
LOTS = pd.read_csv("lots_chen_whitfield.csv")
FIELDS = {"normal_turnover": "number", "normal_tax": "number", "crisis_feasible": "bool", "days_to_cap": "number",
          "crisis_turnover": "number", "crisis_tax": "number", "crisis_tracking": "number", "advice": "text"}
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


def caps_of(cap, index):
    return cap.reindex(index).to_numpy(float) if isinstance(cap, pd.Series) else np.full(len(index), float(cap))


def judged(s, lots, prices, target, cov, costs, max_trade, cap, label, delta=4.0, rate=0.20, horizon=1.0):
    got = s.call("liquidity_plan", lots, prices, target, cov, delta, costs, rate, max_trade, cap=cap, horizon=horizon)
    expect.true(isinstance(got, dict) and {"weights", "sales", "tax", "cost"} <= set(got),
                f"`liquidity_plan({label})` should return a dict with 'weights', 'sales', 'tax' and 'cost'; it returned {short(got)}.")
    index = list(cov.index)
    V, w0, owner, lot_w, gain, price = book(lots, prices, index)
    capv = caps_of(cap, index)
    limit = max_trade.reindex(index).to_numpy(float) / V
    w = got["weights"]
    expect.true(isinstance(w, pd.Series) and list(w.index) == index,
                f"`liquidity_plan({label})['weights']` should be a Series indexed like cov; it is {short(w)}.")
    w = w.to_numpy(float)
    worst = np.max(np.abs(w - w0) - limit)
    ok = w.min() >= -FEAS and (w - capv).max() <= FEAS and abs(w.sum() - 1) <= FEAS and worst <= FEAS
    expect.true(bool(ok), f"`liquidity_plan({label})['weights']` breaks a rule: weights {w.min():.2e} to {w.max():.5f}, sum "
                f"{w.sum():.6f}, largest excess over a cap {max((w - capv).max(), 0):.2e}, largest trade beyond its limit "
                f"{max(worst, 0) * V:,.0f} in the account's currency.")
    sales = got["sales"]
    expect.true(isinstance(sales, pd.DataFrame) and {"ticker", "acquired", "quantity"} <= set(sales.columns),
                f"`liquidity_plan({label})['sales']` should be a DataFrame with ticker, acquired and quantity; it is {short(sales)}.")
    key = {(t, str(a)): k for k, (t, a) in enumerate(zip(lots["ticker"], lots["acquired"]))}
    sold = np.zeros(len(lots))
    for row in sales.itertuples():
        k = key.get((row.ticker, str(row.acquired)))
        expect.true(k is not None, f"`liquidity_plan({label})['sales']` sells from a lot the account does not hold: {row.ticker} {row.acquired}.")
        sold[k] += float(row.quantity)
    expect.true(sold.min() >= -1e-9 and (sold - lots["quantity"].to_numpy(float)).max() * price.max() <= FEAS * V,
                f"`liquidity_plan({label})['sales']` sells more shares from a lot than it holds, or a negative quantity.")
    by_share = np.zeros(len(index))
    np.add.at(by_share, owner, sold * price / V)
    expect.true(np.abs(by_share - np.maximum(w0 - w, 0)).max() <= FEAS,
                f"`liquidity_plan({label})`: the lots sold do not add up to each share's reduction.")
    tax = rate * float(np.sum(np.maximum(0.0, price - lots["cost"].to_numpy(float)) * sold))
    expect.close(float(got["tax"]), tax, rel=1e-6, tol=1.0, what=f"liquidity_plan({label})['tax'] (from the lots you sold)")
    t, c = (x.reindex(index).fillna(0).to_numpy(float) for x in (target, costs))
    expect.close(float(got["cost"]), float(c @ np.abs(w - w0) * V), rel=1e-6, tol=1.0, what=f"liquidity_plan({label})['cost']")
    S = cov.loc[index, index].to_numpy(float)
    ref = reference_plan(w0, t, S, c, owner, lot_w, gain, tax_rate=rate, cap=capv, horizon=horizon, max_trade=limit, delta=delta)
    d = w - t
    mine = float(-delta / 2 * d @ S @ d - (c @ np.abs(w - w0) + tax / V) / horizon)
    expect.true(mine >= ref[2] - OPT, f"`liquidity_plan({label})`: objective {mine:.8f} with the tax your sales realise, but a "
                f"plan meeting every rule reaches {ref[2]:.8f}.")
    return got, ref, V, w0


def day_one_caps():
    V, w0, *_ = book(LOTS, TODAY, T)
    return pd.Series(np.maximum(0.10, w0 - CRISIS_LIMIT.reindex(T).to_numpy(float) / V), index=T)


@check("A normal day for the Chen-Whitfields", concept="opt.tax_aware",
       feedback="The Apply's plan with one more rule per share: neither the buys nor the lot sales of a share may exceed its "
       "trade limit, max_trade / V as a weight.")
def normal_day(s):
    judged(s, LOTS, TODAY, TARGET, COV, NORMAL, NORMAL_LIMIT, 0.10, "lots, prices, target, cov, 4.0, normal costs, 0.2, normal limits, cap=0.10")


@check("A crisis day cannot restore the cap", category="edge", concept="fin.liquidity",
       feedback="ALD must fall to the cap, and at crisis volumes the desk cannot sell that much in a day. No plan meets every "
       "rule: raise ValueError beginning \"infeasible\".")
def crisis_infeasible(s):
    err = expect.raises(ValueError, s.fn("liquidity_plan"), LOTS, TODAY, TARGET, COV, 4.0, CRISIS, 0.20, CRISIS_LIMIT, cap=0.10,
                        what="liquidity_plan(..., crisis costs, 0.2, crisis limits, cap=0.10)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")


@check("The first crisis day, caps by share", concept="opt.bounds_constraints",
       feedback="A cap given as a Series applies share by share; with the day-one caps every rule can be met, and the plan "
       "must be the best under the crisis costs and limits.")
def crisis_day_one(s):
    judged(s, LOTS, TODAY, TARGET, COV, CRISIS, CRISIS_LIMIT, day_one_caps(), "..., crisis costs, crisis limits, cap=day-one caps")


@check("FINDINGS: a normal day and a crisis day", concept="opt.cost_aware_objective",
       feedback="Limits are 20% of the day's volume times today's price; days_to_cap is the largest ceil(excess / limit) over "
       "the shares above the cap; the crisis figures are the first day's plan with the day-one caps.")
def findings(s):
    found = s.findings(FIELDS)
    index = T
    V, w0, owner, lot_w, gain, price = book(LOTS, TODAY, index)
    S = COV.to_numpy(float)
    t = TARGET.reindex(index).fillna(0).to_numpy(float)
    ref = reference_plan(w0, t, S, NORMAL.to_numpy(float), owner, lot_w, gain, tax_rate=0.2, cap=0.10,
                         max_trade=NORMAL_LIMIT.to_numpy(float) / V)
    expect.close(found["normal_turnover"], float(np.abs(ref[0] - w0).sum()), tol=2e-3, what='FINDINGS["normal_turnover"]')
    expect.close(found["normal_tax"], 0.2 * float(gain @ ref[1]) * V, rel=2e-3, what='FINDINGS["normal_tax"]')
    expect.equal(found["crisis_feasible"], False, what='FINDINGS["crisis_feasible"]')
    limit = CRISIS_LIMIT.to_numpy(float)
    days = max(math.ceil((w0[i] - 0.10) * V / limit[i]) for i in range(len(index)) if w0[i] > 0.10)
    expect.equal(int(found["days_to_cap"]), days, what='FINDINGS["days_to_cap"]')
    ref = reference_plan(w0, t, S, CRISIS.to_numpy(float), owner, lot_w, gain, tax_rate=0.2, cap=day_one_caps().to_numpy(float),
                         max_trade=limit / V)
    d = ref[0] - t
    expect.close(found["crisis_turnover"], float(np.abs(ref[0] - w0).sum()), tol=2e-3, what='FINDINGS["crisis_turnover"]')
    expect.close(found["crisis_tax"], 0.2 * float(gain @ ref[1]) * V, rel=2e-3, what='FINDINGS["crisis_tax"]')
    expect.close(found["crisis_tracking"], float(-2 * d @ S @ d), rel=2e-3, what='FINDINGS["crisis_tracking"]')


@check("Inputs are left unchanged", category="quality", concept="opt.linear_constraints",
       feedback="Work on copies: never edit the caller's lots, prices, target, covariance, costs, limits or caps.")
def no_mutation(s):
    s.expect_no_mutation("liquidity_plan", LOTS.copy(), TODAY.copy(), TARGET.copy(), COV.copy(), 4.0, NORMAL.copy(), 0.2,
                         NORMAL_LIMIT.copy(), day_one_caps())


def random_case(seed, n=7):
    rng = np.random.default_rng(seed)
    names = [f"L{i}" for i in range(n)]
    x = rng.normal(0, 0.011, (400, n)) + rng.normal(0, 0.007, (400, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    prices = pd.Series(rng.uniform(20, 120, n), index=names)
    rows = [(names[i], f"202{3 + k}-0{k + 2}-1{i}", int(rng.integers(300, 2000)), round(float(prices.iloc[i] * rng.uniform(0.6, 1.3)), 2))
            for i in range(4) for k in range(3)]
    lots = pd.DataFrame(rows, columns=["ticker", "acquired", "quantity", "cost"])
    target = pd.Series(1.0 / (n - 2), index=names[2:])
    costs = pd.Series(rng.uniform(0.0008, 0.003, n), index=names)
    V = float((lots["quantity"] * prices.reindex(lots["ticker"]).to_numpy()).sum())
    return lots, prices, target, cov, costs, V


@check("Hidden check", hidden=True, category="numerical", concept="fin.liquidity",
       feedback="A hidden account where the trade limits bind on purchases as well as sales, with caps by share in another "
       "order, another rate and horizon. A limit applies to the value bought and to the value sold of each share.")
def hidden_limits(s):
    lots, prices, target, cov, costs, V = random_case(20261210)
    limits = pd.Series(np.random.default_rng(1).uniform(0.02, 0.08, len(cov)) * V, index=cov.index).iloc[::-1]
    caps = pd.Series(0.45, index=cov.index).iloc[::-1]
    caps.iloc[0] = 0.30
    judged(s, lots, prices, target, cov, costs, limits, caps, "hidden account", rate=0.3, horizon=2.0)


@check("Hidden check", hidden=True, category="edge", concept="opt.bounds_constraints",
       feedback="A hidden account whose largest holding is above its cap by more than one day's trade limit allows: raise "
       "ValueError beginning \"infeasible\".")
def hidden_infeasible(s):
    lots, prices, target, cov, costs, V = random_case(20261211)
    err = expect.raises(ValueError, s.fn("liquidity_plan"), lots, prices, target, cov, 4.0, costs, 0.2,
                        pd.Series(0.01 * V, index=cov.index), cap=0.25, what="liquidity_plan(hidden account)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")


@check("Hidden check", hidden=True, category="edge", concept="opt.tax_aware",
       feedback="A hidden account with limits so wide they never bind: the plan must be the ordinary tax-aware plan.")
def hidden_wide(s):
    lots, prices, target, cov, costs, V = random_case(20261212)
    judged(s, lots, prices, target, cov, costs, pd.Series(10 * V, index=cov.index), 0.40, "hidden account")
