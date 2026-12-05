import cvxpy as cp
import numpy as np
import pandas as pd


class MaxSharpe:
    """Long-only, capped maximum-Sharpe weights by the y-transform, compiled once and re-solved for new returns."""

    def __init__(self, S, cap):
        self.excess = cp.Parameter(len(S))
        self.y = cp.Variable(len(S))
        self.problem = cp.Problem(cp.Minimize(cp.quad_form(self.y, cp.psd_wrap(S))),
                                  [self.excess @ self.y == 1, self.y >= 0, self.y <= cap * cp.sum(self.y)])

    def __call__(self, m, rf):
        self.excess.value = m - rf
        self.problem.solve()
        return self.y.value / self.y.value.sum()


def shape(w, cap):
    return tuple(0 if x <= 1e-6 else 2 if x >= cap - 1e-6 else 1 for x in w)


def first_change(solver, m, rf, cap, k, direction, limit, step=0.005):
    """Smallest |shift| in the given direction at which the shape changes: scan, then bisect the first bracket."""
    base = shape(solver(m, rf), cap)

    def changed(t):
        x = m.copy()
        x[k] += direction * t
        return shape(solver(x, rf), cap) != base

    lo = 0.0
    while lo < limit:
        hi = min(lo + step, limit)
        if changed(hi):
            while hi - lo > 1e-6:
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if changed(mid) else (mid, hi)
            return direction * (lo + hi) / 2
        lo = hi
    return direction * limit


def stability_intervals(mu, cov, rf, cap=1.0, limit=0.05):
    m = mu.to_numpy(dtype=float)
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    solver = MaxSharpe(S, cap)
    rows = [[first_change(solver, m, rf, cap, k, d, limit) for d in (-1, +1)] for k in range(len(m))]
    return pd.DataFrame(rows, index=mu.index, columns=["down", "up"])


funds = ["MWEI", "MWEF", "HAEF", "SGBE", "KGLD"]
mu = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(funds)
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
cov = nav[funds].pct_change().iloc[1:].cov() * 252
rf = 0.03303

report = stability_intervals(mu, cov, rf, cap=0.5)
weights = MaxSharpe(cov.to_numpy(), 0.5)(mu.to_numpy(), rf)
print(pd.Series(weights, index=funds).round(4).to_dict())
print(report.round(5))

FINDINGS = {
    "mwei_weight": float(weights[0]),
    "mwei_down": float(report.loc["MWEI", "down"]),
    "haef_up": float(report.loc["HAEF", "up"]),
    "sgbe_down": float(report.loc["SGBE", "down"]),
    "smallest_move": float(report.abs().to_numpy().min()),
    "advice": "The portfolio hangs on assumptions that differ by fractions of a point: a third of a point swaps the "
              "equity sleeve between two funds tracking the same index, and half a point on the bond yield lifts SGBE "
              "off its cap. Choose between MWEI and MWEF on cost and dealing, fix that choice outside the optimiser, and "
              "read every weight here as conditional on the committee's assumptions and three years of covariance.",
}
print({k: round(v, 6) if isinstance(v, float) else v for k, v in FINDINGS.items()})
