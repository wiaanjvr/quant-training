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
_lots = pd.read_csv("lots_goldfarb.csv")
_value = _lots["quantity"] * _px.iloc[-1][_lots["ticker"]].to_numpy()
CURRENT = _value.groupby(_lots["ticker"]).sum() / _value.sum()
FEAS, OPT = 2e-4, 5e-6     # c5_definitions.md section 9: every solver tried is within 1.1e-6; a round-trip cost misses by 1.5e-5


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


def aligned(index, *series):
    return [s.reindex(index).fillna(0).to_numpy(float) for s in series]


def judged(s, current, target, cov, delta, costs, cap, max_turnover, horizon, label):
    got = s.call("cost_aware_weights", current, target, cov, delta, costs, cap=cap, max_turnover=max_turnover, horizon=horizon)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(cov.index),
                f"`cost_aware_weights({label})` should return a Series indexed like cov; it returned {short(got)}.")
    w = got.to_numpy(float)
    w0, t, c = aligned(cov.index, current, target, costs)
    S = cov.to_numpy(float)
    ok = w.min() >= -FEAS and w.max() <= cap + FEAS and abs(w.sum() - 1) <= FEAS
    ok = ok and (max_turnover is None or np.abs(w - w0).sum() <= max_turnover + FEAS)
    expect.true(bool(ok), f"`cost_aware_weights({label})` breaks a rule: weights {w.min():.2e} to {w.max():.5f}, sum "
                f"{w.sum():.6f}, turnover {np.abs(w - w0).sum():.5f} (long-only, at most {cap}, fully invested"
                + (f", turnover at most {max_turnover}" if max_turnover is not None else "") + ", each to within 0.0002).")
    n = len(w0)
    ref = reference_plan(w0, t, S, c, np.arange(n), np.maximum(w0, 0), np.zeros(n), cap=cap, horizon=horizon,
                         max_turnover=max_turnover, delta=delta)
    d = w - t
    mine = float(-delta / 2 * d @ S @ d - c @ np.abs(w - w0) / horizon)
    expect.true(mine >= ref[2] - OPT, f"`cost_aware_weights({label})`: objective {mine:.8f}, but a plan meeting the rules "
                f"reaches {ref[2]:.8f}.")


@check("tracking_utility: the Goldfarbs against the target", concept="opt.cost_aware_objective",
       feedback="-delta / 2 (w - t)' Sigma (w - t), with every ticker the account or the target leaves out holding zero.")
def tracking(s):
    w0, t = aligned(COV.index, CURRENT, TARGET)
    d = w0 - t
    ref = float(-2.0 * d @ COV.to_numpy() @ d)
    expect.close(s.call("tracking_utility", CURRENT, TARGET, COV, 4.0), ref, rel=1e-9, what="tracking_utility(current, target, cov, 4.0)")
    expect.close(s.call("tracking_utility", CURRENT.iloc[::-1], TARGET, COV.iloc[::-1, ::-1], 4.0), ref, rel=1e-9,
                 what="tracking_utility(current reversed, target, cov reversed, 4.0)")


@check("trading_cost counts every trade once", concept="fin.trading_costs",
       feedback="Each share pays its one-way cost on the value traded, |w - w0|, including shares bought from nothing or sold "
       "to nothing: a buy and a sale are each one side, never the full spread twice.")
def cost(s):
    current = pd.Series({"ABE": 0.5, "KSC": 0.5})
    proposed = pd.Series({"KSC": 0.3, "PNF": 0.7})
    costs = pd.Series({"ABE": 0.0013, "KSC": 0.0016, "PNF": 0.0011})
    expect.close(s.call("trading_cost", current, proposed, costs), 0.5 * 0.0013 + 0.2 * 0.0016 + 0.7 * 0.0011, rel=1e-12,
                 what="trading_cost(current, proposed, costs)")


@check("The Goldfarbs' plan, no turnover limit", concept="opt.cost_aware_objective",
       feedback="Maximise the tracking utility less sum c |w - w0| / H: split each trade into a buy and a sale, both "
       "non-negative, and keep the budget, the floor at zero and the cap.")
def goldfarb(s):
    judged(s, CURRENT, TARGET, COV, 4.0, COSTS, 0.10, None, 1.0, "current, target, cov, 4.0, costs, cap=0.10")


@check("The Goldfarbs' plan with a turnover limit of 0.2", concept="opt.turnover_constraint",
       feedback="Turnover counts buys and sales: sum(buy) + sum(sell) <= max_turnover, one more linear constraint.")
def goldfarb_limited(s):
    judged(s, CURRENT, TARGET, COV, 4.0, COSTS, 0.10, 0.2, 1.0, "..., cap=0.10, max_turnover=0.2")


@check("A limit the mandate cannot live with", category="edge", concept="opt.turnover_constraint",
       feedback="Restoring the cap needs the excess sold and reinvested; a smaller turnover limit makes the problem infeasible. "
       "Raise ValueError beginning \"infeasible\" rather than returning a plan that breaks a rule.")
def too_tight(s):
    err = expect.raises(ValueError, s.fn("cost_aware_weights"), CURRENT, TARGET, COV, 4.0, COSTS, cap=0.10, max_turnover=0.1,
                        what="cost_aware_weights(..., cap=0.10, max_turnover=0.1)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")


@check("Other horizons, and free trading", category="edge", concept="calc.objective_design",
       feedback="Costs are divided by the horizon: a longer horizon trades more. With no costs at all the plan is the target "
       "itself, when the target meets the rules.")
def horizons(s):
    judged(s, CURRENT, TARGET, COV, 4.0, COSTS, 0.10, None, 3.0, "..., cap=0.10, horizon=3.0")
    judged(s, CURRENT, TARGET, COV, 4.0, COSTS * 0, 0.10, None, 1.0, "..., zero costs, cap=0.10")


@check("Inputs are left unchanged", category="quality", concept="opt.linear_constraints",
       feedback="Align copies of the inputs; never edit the caller's Series or DataFrame.")
def no_mutation(s):
    s.expect_no_mutation("cost_aware_weights", CURRENT.copy(), TARGET.copy(), COV.copy(), 4.0, COSTS.copy(), 0.10)


@check("A different universe in a different order", category="edge", concept="opt.bounds_constraints",
       feedback="Work with the universe that cov names, in its order: current, target and costs may be in any order and may "
       "leave tickers out.")
def shuffled(s):
    rng = np.random.default_rng(20261206)
    names = [f"X{i}" for i in range(8)]
    x = rng.normal(0, 0.012, (300, 8)) + rng.normal(0, 0.008, (300, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names).iloc[::-1, ::-1]
    current = pd.Series({"X0": 0.4, "X3": 0.35, "X5": 0.25})
    target = pd.Series({"X1": 0.2, "X2": 0.2, "X3": 0.2, "X6": 0.2, "X7": 0.2})
    costs = pd.Series(rng.uniform(0.001, 0.004, 8), index=names).sample(frac=1.0, random_state=1)
    judged(s, current, target, cov, 6.0, costs, 0.30, 0.9, 2.0, "an eight-share universe")
