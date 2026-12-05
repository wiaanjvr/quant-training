import cvxpy as cp
import numpy as np
import pandas as pd


def allocate_goal(assets, covariance, current, scenarios, profile, mandate, kappa=1.0):
    """One robust, cost-aware allocation inside hard family goals and named scenarios."""
    names = list(assets.index)
    S = covariance.loc[names, names].to_numpy(dtype=float)
    scenario_rows = scenarios.reindex(columns=names).to_numpy(dtype=float)
    robust = assets["expected_return"].to_numpy(float) - float(kappa) * assets["return_se"].to_numpy(float)
    income = assets["income"].to_numpy(float)
    costs = assets["trade_cost"].to_numpy(float)
    old = current.reindex(names).to_numpy(float)
    cap = float(mandate.get("max_position", 1.0))
    excluded = set(mandate.get("exclude", []))

    w = cp.Variable(len(names))
    trade = cp.Variable(len(names), nonneg=True)
    score = (float(profile["growth_weight"]) * robust @ w
             + float(profile["income_weight"]) * income @ w
             - float(profile["risk_aversion"]) / 2 * cp.quad_form(w, cp.psd_wrap(S))
             - costs @ trade / float(profile["horizon"]))
    rules = [cp.sum(w) == 1, w >= 0, w <= cap,
             trade >= w - old, trade >= old - w]
    if "income_floor" in mandate:
        rules.append(income @ w >= float(mandate["income_floor"]))
    if "max_scenario_loss" in mandate:
        rules.append(scenario_rows @ w >= -float(mandate["max_scenario_loss"]))
    for i, ticker in enumerate(names):
        if ticker in excluded:
            rules.append(w[i] == 0)
    problem = cp.Problem(cp.Maximize(score), rules)
    problem.solve(solver=cp.CLARABEL)
    if problem.status not in (cp.OPTIMAL, cp.OPTIMAL_INACCURATE):
        raise ValueError(f"infeasible: the mandate has no portfolio ({problem.status})")
    weights = pd.Series(np.asarray(w.value, dtype=float), index=names)
    variance = float(weights @ S @ weights)
    one_off = float(costs @ np.abs(weights.to_numpy() - old))
    scenario_returns = pd.Series(scenario_rows @ weights.to_numpy(), index=scenarios.index)
    scalar = (float(profile["growth_weight"]) * robust @ weights.to_numpy()
              + float(profile["income_weight"]) * income @ weights.to_numpy()
              - float(profile["risk_aversion"]) / 2 * variance
              - one_off / float(profile["horizon"]))
    return {
        "weights": weights,
        "robust_growth": float(robust @ weights.to_numpy()),
        "income": float(income @ weights.to_numpy()),
        "volatility": float(np.sqrt(max(variance, 0.0))),
        "trade_cost": one_off,
        "score": float(scalar),
        "scenario_returns": scenario_returns,
        "worst_scenario_loss": float(max(0.0, -scenario_returns.min())),
    }


ASSETS = pd.DataFrame({
    "expected_return": [0.082, 0.072, 0.0385, 0.023],
    "income": [0.018, 0.010, 0.042, 0.002],
    "return_se": [0.060, 0.080, 0.040, 0.050],
    "trade_cost": [0.012, 0.030, 0.003, 0.008],
}, index=["MWEI", "HAEF", "SGBE", "KGLD"])
VOL = np.array([0.18, 0.16, 0.07, 0.10])
CORR = np.array([[1.0, 0.82, 0.20, 0.05],
                 [0.82, 1.0, 0.15, 0.03],
                 [0.20, 0.15, 1.0, -0.15],
                 [0.05, 0.03, -0.15, 1.0]])
COV = pd.DataFrame(np.outer(VOL, VOL) * CORR, index=ASSETS.index, columns=ASSETS.index)
CURRENT = pd.Series([0.45, 0.15, 0.30, 0.10], index=ASSETS.index)
SCENARIOS = pd.DataFrame([[-0.28, -0.25, -0.03, 0.10],
                          [-0.12, -0.10, 0.02, -0.05],
                          [0.05, 0.04, -0.08, 0.15]],
                         index=["equity sell-off", "rate reversal", "inflation break"],
                         columns=ASSETS.index)
PROFILES = {
    "trust": {"growth_weight": 0.85, "income_weight": 0.15, "risk_aversion": 0.75, "horizon": 3.0},
    "balanced": {"growth_weight": 0.60, "income_weight": 0.40, "risk_aversion": 2.0, "horizon": 2.0},
    "parents": {"growth_weight": 0.25, "income_weight": 0.75, "risk_aversion": 4.0, "horizon": 1.0},
}
MANDATE = {"max_position": 0.55, "income_floor": 0.025, "max_scenario_loss": 0.15}
PLANS = {name: allocate_goal(ASSETS, COV, CURRENT, SCENARIOS, profile, MANDATE) for name, profile in PROFILES.items()}
FINDINGS = {
    "trust_mwei": float(PLANS["trust"]["weights"]["MWEI"]),
    "balanced_income": PLANS["balanced"]["income"],
    "balanced_volatility": PLANS["balanced"]["volatility"],
    "balanced_trade_cost": PLANS["balanced"]["trade_cost"],
    "balanced_scenario_loss": PLANS["balanced"]["worst_scenario_loss"],
    "chosen_profile": "balanced",
    "advice": (
        "The family chose the balanced profile after comparing a trust-first and a parents-first alternative. It meets "
        "the hard income and named-scenario goals with a disclosed cost and uncertainty assumption; none of those "
        "figures is a forecast of future return."
    ),
}

report = f"""# The family's multi-objective allocation

## Question
How can the same USD portfolio serve the parents' income goal, the grandchildren's trust and a 15% limit in the three
named stress scenarios, while the plan prices uncertainty and the one-off cost of the move?

## Method
For each profile the robust expected-return box subtracts one annual standard error from every expected return. The
profile scalarises robust growth and income, subtracts the C5 risk-aversion penalty and divides one-off trade cost by
the stated horizon. The optimiser keeps the budget, long-only rule, 55% position cap, 2.5% income floor and every
named-scenario return at or above -15%; the formulation used the supplied annual covariance and simplified costs.

## Results
The family chose {FINDINGS['chosen_profile']}. Its income is {FINDINGS['balanced_income']:.4%}, its annual
volatility is {FINDINGS['balanced_volatility']:.4%}, its one-off trade cost is
{FINDINGS['balanced_trade_cost']:.4%} and its worst named-scenario loss is
{FINDINGS['balanced_scenario_loss']:.4%}. The trust-first plan holds {FINDINGS['trust_mwei']:.4%} in MWEI, which shows
how the growth weight changes the allocation rather than producing one universally best portfolio.

## Limitations
The 15% number is the worst of three one-period scenario rows, not a promise about a future maximum drawdown. The
expected returns, standard errors, covariance window, scenario returns, costs and holding horizon are assumptions.
The box uncertainty set may omit the true error, correlations can change and an unseen market path can be worse.
Nothing in this report forecasts the family's return.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)

print({key: value for key, value in FINDINGS.items() if key != "advice"})
