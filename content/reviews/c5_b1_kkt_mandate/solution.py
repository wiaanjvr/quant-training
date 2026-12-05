import cvxpy as cp
import pandas as pd


def capped_min_variance(cov, cap):
    """Minimum-variance weights under one common position cap."""
    n = len(cov)
    if cap < 1 / n:
        raise ValueError("infeasible: n assets cannot sum to one under this cap")
    w = cp.Variable(n)
    problem = cp.Problem(
        cp.Minimize(cp.quad_form(w, cp.psd_wrap(cov.to_numpy(float)))),
        [cp.sum(w) == 1, w >= 0, w <= cap],
    )
    problem.solve(solver=cp.CLARABEL)
    return pd.Series(w.value, index=cov.index)
