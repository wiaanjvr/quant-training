# Explore: Lagrange by hand for two assets, then caps and their multipliers for three. Nothing here is graded.
import numpy as np
from scipy.optimize import minimize

# Two assets: the minimum-variance split from the Lagrange conditions.
sd1, sd2, rho = 0.16, 0.06, 0.2          # equities and government bonds, research's assumptions
cov12 = rho * sd1 * sd2
w1 = (sd2**2 - cov12) / (sd1**2 + sd2**2 - 2 * cov12)
v_min = (sd1**2 * sd2**2 - cov12**2) / (sd1**2 + sd2**2 - 2 * cov12)
lam = 2 * v_min
print(f"w1 = {w1:.4f}, w2 = {1 - w1:.4f}, minimum volatility {np.sqrt(v_min):.4f}, multiplier {lam:.6f}")


def v_star(budget):
    """Minimum variance when the two weights must add up to `budget` instead of 1."""
    return budget**2 * v_min


# Three assets: equities, government bonds, gold, long-only with a cap on each weight.
vol = np.array([0.16, 0.06, 0.15])
corr = np.array([[1.0, 0.2, 0.0], [0.2, 1.0, 0.1], [0.0, 0.1, 1.0]])
cov = np.outer(vol, vol) * corr


def solve(cap, ftol=1e-12):
    """Minimum variance, fully invested, 0 <= w <= cap, by SLSQP."""
    n = len(cov)
    return minimize(lambda w: w @ cov @ w, np.full(n, 1 / n), jac=lambda w: 2 * cov @ w, method="SLSQP",
                    bounds=[(0.0, cap)] * n,
                    constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)}],
                    options={"ftol": ftol, "maxiter": 500})


free = solve(1.0)
print("Long-only:", free.x.round(4), "volatility", round(float(np.sqrt(free.fun)), 4))
print("Marginal variances 2 cov w:", (2 * cov @ free.x).round(6))
