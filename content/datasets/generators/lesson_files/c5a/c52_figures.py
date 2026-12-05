"""C5.2 (Minimum variance and maximum Sharpe): every figure the lesson quotes. Capital market assumptions, 3-year
covariance, r_f = latest USD 3M yield. Long-only maximum Sharpe by the y-transform QP solved with the exact active-set
method of c5_common; break-even shifts by bisection on that exact solver (state changes detected at 1e-9)."""
import numpy as np

from c5_common import cma, fund_cov, latest_yield, max_sharpe_box, min_variance, sharpe

rf = latest_yield()
F4 = ["MWEI", "HAEF", "SGBE", "KGLD"]
F5 = ["MWEI", "MWEF", "HAEF", "SGBE", "KGLD"]


def state(w, cap):
    return tuple(0 if x < 1e-9 else 2 if x > cap - 1e-9 else 1 for x in w)


def solve(mu, S, cap):
    return max_sharpe_box(mu, S, rf, None if cap >= 1 else cap)


def break_even(mu, S, i, cap, direction, limit=0.05):
    base = state(solve(mu, S, cap), cap)
    m = mu.copy(); m[i] += direction * limit
    if state(solve(m, S, cap), cap) == base:
        return direction * limit
    lo, hi = 0.0, limit
    for _ in range(50):
        mid = (lo + hi) / 2
        m = mu.copy(); m[i] += direction * mid
        lo, hi = (mid, hi) if state(solve(m, S, cap), cap) == base else (lo, mid)
    return direction * (lo + hi) / 2


mu, S = cma(F4).values, fund_cov(F4).values
w = solve(mu, S, 1.0)
print("max Sharpe", dict(zip(F4, w.round(4))), "Sharpe", sharpe(w, mu, S, rf), "vol", np.sqrt(w @ S @ w), "ret", w @ mu)
A = np.vstack([np.ones(4)])
mv = min_variance(S, A, np.array([1.0]), -np.eye(4), np.zeros(4))
print("min variance", dict(zip(F4, mv.round(4))), "vol", np.sqrt(mv @ S @ mv), "Sharpe", sharpe(mv, mu, S, rf))
x = np.linalg.solve(S, mu - rf)
wt = x / x.sum()
print("tangency", dict(zip(F4, wt.round(3))), "Sharpe", sharpe(wt, mu, S, rf))
J = (np.eye(4) - np.outer(wt, np.ones(4))) @ np.linalg.solve(S, np.eye(4)) / x.sum()
print("dw/dmu_HAEF", dict(zip(F4, J[:, 1].round(1))), "-> half a point moves MWEI by", J[0, 1] * 0.005)
print("condition number", np.linalg.cond(S))
enter = break_even(mu, S, 1, 1.0, +1)
m = mu.copy(); m[1] += enter + 1e-6
print("HAEF enters at", enter, dict(zip(F4, solve(m, S, 1.0).round(4))))
# MWEI leaves: break-even from just after HAEF enters
m0 = mu.copy(); m0[1] += enter + 1e-4
leave = enter + 1e-4 + break_even(m0, S, 1, 1.0, +1)
m = mu.copy(); m[1] += leave + 1e-6
wl = solve(m, S, 1.0)
print("MWEI leaves at", leave, dict(zip(F4, wl.round(4))), "Sharpe new", sharpe(wl, m, S, rf), "base under shifted",
      sharpe(w, m, S, rf), "in alpha standard errors (0.0234)", leave / 0.0234)
# Master: five funds, cap 0.5
mu5, S5 = cma(F5).values, fund_cov(F5).values
w5 = solve(mu5, S5, 0.5)
print("five funds cap 0.5", dict(zip(F5, w5.round(4))), "Sharpe", sharpe(w5, mu5, S5, rf), "cond", np.linalg.cond(S5))
for i, f in enumerate(F5):
    print(f, "down", round(break_even(mu5, S5, i, 0.5, -1), 7), "up", round(break_even(mu5, S5, i, 0.5, +1), 7))
