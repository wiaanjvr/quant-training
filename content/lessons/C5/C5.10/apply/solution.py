import cvxpy as cp
import numpy as np
import pandas as pd


def goal_frontier(assets, covariance, current, profiles, mandate, kappa=1.0):
    """A labelled allocation for each family preference profile, plus a table-only Pareto screen."""
    names = list(assets.index)
    S = covariance.loc[names, names].to_numpy(dtype=float)
    mu = assets["expected_return"].to_numpy(dtype=float)
    robust = mu - float(kappa) * assets["return_se"].to_numpy(dtype=float)
    income = assets["income"].to_numpy(dtype=float)
    costs = assets["trade_cost"].to_numpy(dtype=float)
    old = current.reindex(names).to_numpy(dtype=float)
    cap = float(mandate.get("max_position", 1.0))
    excluded = set(mandate.get("exclude", []))
    if len(names) * cap < 1.0 - 1e-12:
        raise ValueError("infeasible: the position caps cannot fund the budget")
    records = []
    for name, profile in profiles.items():
        alpha_growth = float(profile["growth_weight"])
        alpha_income = float(profile["income_weight"])
        delta = float(profile["risk_aversion"])
        horizon = float(profile["horizon"])
        if alpha_growth < 0 or alpha_income < 0 or abs(alpha_growth + alpha_income - 1) > 1e-10:
            raise ValueError("growth_weight and income_weight must be non-negative and sum to one")
        if delta <= 0 or horizon <= 0:
            raise ValueError("risk_aversion and horizon must be positive")
        w, trade = cp.Variable(len(names)), cp.Variable(len(names), nonneg=True)
        score = (alpha_growth * robust @ w + alpha_income * income @ w
                 - delta / 2 * cp.quad_form(w, cp.psd_wrap(S))
                 - costs @ trade / horizon)
        rules = [cp.sum(w) == 1, w >= 0, w <= cap,
                 trade >= w - old, trade >= old - w]
        if "income_floor" in mandate:
            rules.append(income @ w >= float(mandate["income_floor"]))
        for i, ticker in enumerate(names):
            if ticker in excluded:
                rules.append(w[i] == 0)
        problem = cp.Problem(cp.Maximize(score), rules)
        problem.solve(solver=cp.CLARABEL)
        if problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
            raise ValueError(f"infeasible: the {name!r} mandate has no portfolio")
        weights = np.asarray(w.value, dtype=float)
        variance = float(weights @ S @ weights)
        one_off = float(costs @ np.abs(weights - old))
        records.append({
            "profile": name,
            **{ticker: float(weights[i]) for i, ticker in enumerate(names)},
            "robust_growth": float(robust @ weights),
            "income": float(income @ weights),
            "volatility": float(np.sqrt(max(variance, 0.0))),
            "trade_cost": one_off,
            "score": float(alpha_growth * robust @ weights + alpha_income * income @ weights
                           - delta / 2 * variance - one_off / horizon),
        })
    table = pd.DataFrame(records, columns=["profile", *names, "robust_growth", "income",
                                          "volatility", "trade_cost", "score"])
    better = []
    for i, row in table.iterrows():
        dominated = any(
            j != i
            and table.loc[j, "robust_growth"] >= row["robust_growth"]
            and table.loc[j, "income"] >= row["income"]
            and table.loc[j, "volatility"] <= row["volatility"]
            and table.loc[j, "trade_cost"] <= row["trade_cost"]
            and (table.loc[j, "robust_growth"] > row["robust_growth"]
                 or table.loc[j, "income"] > row["income"]
                 or table.loc[j, "volatility"] < row["volatility"]
                 or table.loc[j, "trade_cost"] < row["trade_cost"])
            for j in table.index
        )
        better.append(not dominated)
    table["pareto"] = better
    return table


assets = pd.DataFrame({
    "expected_return": [0.082, 0.072, 0.0385, 0.023],
    "income": [0.018, 0.010, 0.042, 0.002],
    "return_se": [0.060, 0.080, 0.040, 0.050],
    "trade_cost": [0.012, 0.030, 0.003, 0.008],
}, index=["MWEI", "HAEF", "SGBE", "KGLD"])
volatility = np.array([0.18, 0.16, 0.07, 0.10])
correlation = np.array([[1.0, 0.82, 0.20, 0.05],
                        [0.82, 1.0, 0.15, 0.03],
                        [0.20, 0.15, 1.0, -0.15],
                        [0.05, 0.03, -0.15, 1.0]])
covariance = pd.DataFrame(np.outer(volatility, volatility) * correlation, index=assets.index, columns=assets.index)
current = pd.Series([0.45, 0.15, 0.30, 0.10], index=assets.index)
profiles = {
    "trust": {"growth_weight": 0.85, "income_weight": 0.15, "risk_aversion": 0.75, "horizon": 3.0},
    "balanced": {"growth_weight": 0.60, "income_weight": 0.40, "risk_aversion": 2.0, "horizon": 2.0},
    "parents": {"growth_weight": 0.25, "income_weight": 0.75, "risk_aversion": 4.0, "horizon": 1.0},
}
front = goal_frontier(assets, covariance, current, profiles, {"max_position": 0.55, "income_floor": 0.025})
FINDINGS = {
    "trust_mwei": float(front.set_index("profile").loc["trust", "MWEI"]),
    "balanced_income": float(front.set_index("profile").loc["balanced", "income"]),
    "parents_trade_cost": float(front.set_index("profile").loc["parents", "trade_cost"]),
    "lowest_cost_profile": str(front.loc[front["trade_cost"].idxmin(), "profile"]),
    "advice": (
        "The table shows a real choice: trust-first buys more robust growth, balanced raises income, and parents-first "
        "retains more incumbent holdings at a lower one-off cost. The family should pick the profile after seeing its "
        "hard income floor and the assumptions behind every expected return."
    ),
}
print(front.round(6))
print({key: value for key, value in FINDINGS.items() if key != "advice"})
