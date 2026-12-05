# Explore: one family allocation and the preferences behind it.
import cvxpy as cp
import numpy as np
import pandas as pd

assets = ["MWEI", "HAEF", "SGBE", "KGLD"]
expected = pd.Series([0.082, 0.072, 0.0385, 0.023], index=assets)
income = pd.Series([0.018, 0.010, 0.042, 0.002], index=assets)
standard_error = pd.Series([0.060, 0.080, 0.040, 0.050], index=assets)
cost = pd.Series([0.012, 0.030, 0.003, 0.008], index=assets)
current = pd.Series([0.45, 0.15, 0.30, 0.10], index=assets)
volatility = np.array([0.18, 0.16, 0.07, 0.10])
correlation = np.array([[1.0, 0.82, 0.20, 0.05],
                        [0.82, 1.0, 0.15, 0.03],
                        [0.20, 0.15, 1.0, -0.15],
                        [0.05, 0.03, -0.15, 1.0]])
covariance = pd.DataFrame(np.outer(volatility, volatility) * correlation, index=assets, columns=assets)
scenarios = pd.DataFrame([[-0.28, -0.25, -0.03, 0.10],
                          [-0.12, -0.10, 0.02, -0.05],
                          [0.05, 0.04, -0.08, 0.15]],
                         index=["equity_selloff", "rate_reversal", "inflation_break"],
                         columns=assets)

growth_weight = 0.60
income_weight = 0.40
risk_aversion = 2.0
kappa = 0.0
income_floor = 0.025
horizon = 2.0
scenario_limit = 0.15

w = cp.Variable(len(assets))
robust_growth = (expected.to_numpy() - kappa * standard_error.to_numpy()) @ w
score = growth_weight * robust_growth + income_weight * income.to_numpy() @ w
score -= risk_aversion / 2 * cp.quad_form(w, cp.psd_wrap(covariance.to_numpy()))
score -= cost.to_numpy() @ cp.abs(w - current.to_numpy()) / horizon
rules = [cp.sum(w) == 1, w >= 0, w <= 0.55,
         income.to_numpy() @ w >= income_floor,
         scenarios.to_numpy() @ w >= -scenario_limit]
problem = cp.Problem(cp.Maximize(score), rules)
problem.solve(solver=cp.CLARABEL)

if problem.status != cp.OPTIMAL:
    print("infeasible: the client's goals and constraints have no common portfolio")
else:
    weights = pd.Series(w.value, index=assets)
    variance = float(weights @ covariance @ weights)
    robust = float((expected - kappa * standard_error) @ weights)
    print("weights:", weights.round(4).to_dict())
    print(f"robust expected return {robust:.4%}, income {income @ weights:.4%}, "
          f"volatility {np.sqrt(variance):.4%}, trade cost {cost @ np.abs(weights - current):.4%}")
    print(f"worst named scenario {(scenarios @ weights).min():.4%}")
