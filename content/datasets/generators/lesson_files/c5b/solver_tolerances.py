"""The measurements behind the tolerances of C5.6 to C5.P1 (c5_definitions.md sections 8, 9 and 11): how far cvxpy's
default solver, OSQP, SCS and Clarabel, and SLSQP at its default ftol, land from the exact optimum, with and without the
common clean-up np.clip(w, 0, cap); and how far the wrong formulations a player might write land. cvxpy is used here only
to measure players' likely solvers, never as a reference."""
import warnings

import cvxpy as cp
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from c5b_common import (LESSONS, CAP, cost_model, estimates, local_closes, one_way_cost, quarter_ends, rebalance_qp, robust_objective,
                        robust_qp, shrink_covariance, shrink_means, standard_errors, usd_returns, utility_qp)

warnings.filterwarnings("ignore")
r = usd_returns()
T = list(r.columns)
qe = quarter_ends(r.index)
pri = pd.read_csv(LESSONS / "C5.6/files/equilibrium_quarterly.csv", parse_dates=["date"]).pivot(
    index="date", columns="ticker", values="expected_return")[T]


def gaps(m, S, se=None, kappa=0.0):
    ref = robust_qp(m, S, se, 4.0, kappa, CAP) if kappa else utility_qp(m, S)
    best = robust_objective(ref, m, S, se if se is not None else np.zeros(len(m)), 4.0, kappa)
    out = {}
    for solver in ("default", "OSQP", "SCS", "CLARABEL", "SLSQP"):
        if solver == "SLSQP":
            f = lambda w: -robust_objective(w, m, S, se if se is not None else np.zeros(len(m)), 4.0, kappa)  # noqa: E731
            x = minimize(f, np.full(len(m), 1 / len(m)), method="SLSQP", bounds=[(0, CAP)] * len(m),
                         constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}]).x
        else:
            if kappa and solver == "OSQP":
                continue
            w = cp.Variable(len(m))
            obj = m @ w - 2 * cp.quad_form(w, cp.psd_wrap(S)) - (kappa * cp.norm(cp.multiply(se, w)) if kappa else 0)
            problem = cp.Problem(cp.Maximize(obj), [cp.sum(w) == 1, w >= 0, w <= CAP])
            problem.solve() if solver == "default" else problem.solve(solver=solver)
            x = w.value
        for label, v in (("raw", x), ("clipped", np.clip(x, 0, CAP))):
            viol = max(-v.min(), v.max() - CAP, abs(v.sum() - 1))
            gap = best - robust_objective(v, m, S, se if se is not None else np.zeros(len(m)), 4.0, kappa)
            out[(solver, label)] = max(out.get((solver, label), (0, 0))[0], viol), max(out.get((solver, label), (0, 0))[1], gap)
    return out


worst = {}
for q in qe:
    win = r.loc[:q].iloc[-252:]
    mu, S = estimates(win)
    se = standard_errors(win)
    cases = [(mu.to_numpy(), S.to_numpy(), None, 0.0), (mu.to_numpy(), S.to_numpy(), se.to_numpy(), 2.0),
             (shrink_means(mu, se, pri.loc[q], 0.02).to_numpy(), shrink_covariance(S.to_numpy(), 0.5), None, 0.0)]
    for case in cases:
        for key, (viol, gap) in gaps(*case).items():
            old = worst.get(key, (0, 0))
            worst[key] = (max(old[0], viol), max(old[1], gap))
print("C5.6 problems over eight quarter ends (worst violation, worst utility gap):")
for key, (viol, gap) in sorted(worst.items()):
    print(f"  {key[0]:9s} {key[1]:8s} violation {viol:.1e}  gap {gap:.1e}")

# C5.7: the Goldfarbs' tax-aware plan against a plan charging the round trip
S = r.cov().to_numpy() * 252
target = pd.read_csv(LESSONS / "C5.7/files/target.csv").set_index("ticker")["weight"].reindex(T).fillna(0).to_numpy()
lots = pd.read_csv(LESSONS / "C5.7/files/lots_goldfarb.csv")
px = local_closes().iloc[-1]
lots["price"] = px[lots.ticker].to_numpy()
V = float((lots.quantity * lots.price).sum())
w0 = ((lots.quantity * lots.price).groupby(lots.ticker).sum().reindex(T).fillna(0) / V).to_numpy()
L = (np.array([T.index(t) for t in lots.ticker]), (lots.quantity * lots.price / V).to_numpy(), np.maximum(0, 1 - lots.cost / lots.price).to_numpy())
c = one_way_cost(cost_model().loc[T, "spread_bps"])
best = rebalance_qp(w0, target, S, c, lots=L, tax_rate=0.2, cap=0.10)
twice = rebalance_qp(w0, target, S, 2 * c, lots=L, tax_rate=0.2, cap=0.10)
w = twice[0]
d = w - target
tax = 0.2 * (twice[1] * L[2]).sum()
print("C5.7: a round-trip cost misses the optimum by", best[2] - (-2 * d @ S @ d - (c @ np.abs(w - w0) + tax)))
