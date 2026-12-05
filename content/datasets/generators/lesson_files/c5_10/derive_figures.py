"""Independently derive C5.10's prose figures with a split-trade SLSQP formulation."""
import numpy as np
from scipy.optimize import minimize

ASSETS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MU = np.array([0.082, 0.072, 0.0385, 0.023])
INCOME = np.array([0.018, 0.010, 0.042, 0.002])
SE = np.array([0.060, 0.080, 0.040, 0.050])
COST = np.array([0.012, 0.030, 0.003, 0.008])
CURRENT = np.array([0.45, 0.15, 0.30, 0.10])
VOLATILITY = np.array([0.18, 0.16, 0.07, 0.10])
CORRELATION = np.array([[1.0, 0.82, 0.20, 0.05],
                        [0.82, 1.0, 0.15, 0.03],
                        [0.20, 0.15, 1.0, -0.15],
                        [0.05, 0.03, -0.15, 1.0]])
COV = np.outer(VOLATILITY, VOLATILITY) * CORRELATION
SCENARIOS = np.array([[-0.28, -0.25, -0.03, 0.10],
                      [-0.12, -0.10, 0.02, -0.05],
                      [0.05, 0.04, -0.08, 0.15]])


def qp(delta):
    n = len(MU)
    def objective(w):
        return delta / 2 * w @ COV @ w - MU @ w
    return minimize(objective, np.full(n, 1 / n), method="SLSQP",
                    bounds=[(0, 0.55)] * n,
                    constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}],
                    options={"ftol": 1e-14, "maxiter": 2000})


def goal(profile, kappa=1.0):
    n = len(MU)
    growth = profile["growth_weight"]
    income = profile["income_weight"]
    delta = profile["risk_aversion"]
    horizon = profile["horizon"]

    def objective(x):
        w, trade = x[:n], x[n:]
        score = growth * (MU - kappa * SE) @ w
        score += income * INCOME @ w
        score -= delta / 2 * w @ COV @ w
        score -= COST @ trade / horizon
        return -score

    constraints = [
        {"type": "eq", "fun": lambda x: x[:n].sum() - 1},
        {"type": "ineq", "fun": lambda x: INCOME @ x[:n] - 0.025},
        {"type": "ineq", "fun": lambda x: x[n:] - (x[:n] - CURRENT)},
        {"type": "ineq", "fun": lambda x: x[n:] + (x[:n] - CURRENT)},
        {"type": "ineq", "fun": lambda x: SCENARIOS @ x[:n] + 0.15},
    ]
    start = np.r_[CURRENT, np.zeros(n)]
    result = minimize(objective, start, method="SLSQP",
                      bounds=[(0, 0.55)] * n + [(0, None)] * n,
                      constraints=constraints, options={"ftol": 1e-13, "maxiter": 5000})
    if not result.success:
        raise RuntimeError(result.message)
    return result.x[:n]


for delta in (2.0, 4.0, 8.0):
    result = qp(delta)
    weights = result.x
    print(f"frontier delta={delta:g}: return={(MU @ weights):.6f}, "
          f"volatility={np.sqrt(weights @ COV @ weights):.6f}, weights={weights.round(6)}")

PROFILES = {
    "trust": {"growth_weight": 0.85, "income_weight": 0.15, "risk_aversion": 0.75, "horizon": 3.0},
    "balanced": {"growth_weight": 0.60, "income_weight": 0.40, "risk_aversion": 2.0, "horizon": 2.0},
    "parents": {"growth_weight": 0.25, "income_weight": 0.75, "risk_aversion": 4.0, "horizon": 1.0},
}
for name, profile in PROFILES.items():
    weights = goal(profile)
    print(name, weights.round(6),
          f"robust={(MU - SE) @ weights:.6f}",
          f"income={INCOME @ weights:.6f}",
          f"volatility={np.sqrt(weights @ COV @ weights):.6f}",
          f"cost={COST @ np.abs(weights - CURRENT):.6f}",
          f"worst_scenario={min(SCENARIOS @ weights):.6f}")
