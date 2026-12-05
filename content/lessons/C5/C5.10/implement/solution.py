import cvxpy as cp
import numpy as np
import pandas as pd


def pareto_front(expected, covariance, risk_aversion, cap=1.0):
    """C5 utility portfolios for the supplied risk aversions, with dominance flags."""
    names = list(expected.index)
    mu = expected.to_numpy(dtype=float)
    S = covariance.loc[names, names].to_numpy(dtype=float)
    n = len(names)
    if n * cap < 1.0 - 1e-12:
        raise ValueError("infeasible: the common position cap cannot fund the budget")
    records = []
    for delta in risk_aversion:
        if delta <= 0:
            raise ValueError("risk aversion must be positive")
        w = cp.Variable(n)
        problem = cp.Problem(
            cp.Maximize(mu @ w - delta / 2 * cp.quad_form(w, cp.psd_wrap(S))),
            [cp.sum(w) == 1, w >= 0, w <= cap],
        )
        problem.solve(solver=cp.CLARABEL)
        if problem.status != cp.OPTIMAL:
            raise ValueError(f"infeasible or unsolved: {problem.status}")
        weights = np.asarray(w.value, dtype=float)
        records.append({
            "risk_aversion": float(delta),
            **{name: float(weights[i]) for i, name in enumerate(names)},
            "expected_return": float(mu @ weights),
            "variance": float(weights @ S @ weights),
        })
    table = pd.DataFrame(records, columns=["risk_aversion", *names, "expected_return", "variance"])
    flags = []
    for i in range(len(table)):
        row = table.iloc[i]
        dominated = any(
            j != i
            and table.loc[j, "expected_return"] >= row["expected_return"]
            and table.loc[j, "variance"] <= row["variance"]
            and (table.loc[j, "expected_return"] > row["expected_return"]
                 or table.loc[j, "variance"] < row["variance"])
            for j in range(len(table))
        )
        flags.append(not dominated)
    table["pareto"] = flags
    return table


assets = ["MWEI", "HAEF", "SGBE", "KGLD"]
expected = pd.Series([0.082, 0.072, 0.0385, 0.023], index=assets)
volatility = np.array([0.18, 0.16, 0.07, 0.10])
correlation = np.array([[1.0, 0.82, 0.20, 0.05],
                        [0.82, 1.0, 0.15, 0.03],
                        [0.20, 0.15, 1.0, -0.15],
                        [0.05, 0.03, -0.15, 1.0]])
covariance = pd.DataFrame(np.outer(volatility, volatility) * correlation, index=assets, columns=assets)
front = pareto_front(expected, covariance, [2.0, 4.0, 8.0], cap=0.55)
print(front.round(6))
