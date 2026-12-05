import numpy as np


def two_fund_sharpe(excess, vol, corr):
    """Long-only maximum-Sharpe weight in the first of two funds, and the first fund's break-even excess return."""
    s12 = corr * vol[0] * vol[1]
    S = np.array([[vol[0] ** 2, s12], [s12, vol[1] ** 2]])
    x = np.linalg.solve(S, np.array(excess, dtype=float))
    weight = min(max(x[0] / x.sum(), 0.0), 1.0) if x.sum() > 0 else 0.0
    return {"weight": float(weight), "break_even": float(corr * vol[0] / vol[1] * excess[1])}


print(two_fund_sharpe((0.04, 0.01), (0.15, 0.06), 0.2))
