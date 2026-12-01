# Explore: gradient descent on the widget's bowls, and on Tobias's growth fit. Nothing here is graded.
import numpy as np
import pandas as pd

surfaces = {
    "round": lambda w: np.array([2 * w[0], 2 * w[1]]),            # gradient of w1^2 + w2^2
    "elongated": lambda w: np.array([2 * w[0], 20 * w[1]]),       # gradient of w1^2 + 10 w2^2
}


def descend(grad, start, lr, momentum=0.0, tol=1e-6, max_steps=5000):
    """Gradient descent with optional momentum (v = beta v + g; w = w - lr v). Returns (w, steps, status)."""
    w = np.array(start, dtype=float)
    v = np.zeros_like(w)
    for step in range(max_steps):
        g = grad(w)
        if np.linalg.norm(g) <= tol:
            return w, step, "converged"
        v = momentum * v + g
        w = w - lr * v
        if not np.all(np.isfinite(w)) or np.abs(w).max() > 1e12:
            return w, step + 1, "diverged"
    return w, max_steps, "ran out of steps"


surface, lr, momentum = "elongated", 0.085, 0.0
w, steps, status = descend(surfaces[surface], [-3.0, 1.2], lr, momentum)
print(f"{surface}, lr {lr}, momentum {momentum}: {status} after {steps} steps at {w.round(6)}")

# Tobias's growth fit: log revenue against the fiscal year, Brightwater Software (GBP million).
fundamentals = pd.read_csv("fundamentals.csv")
bws = fundamentals[fundamentals["ticker"] == "BWS"].sort_values("fiscal_year")
years = bws["fiscal_year"].to_numpy(dtype=float)
log_revenue = np.log(bws["revenue_m"].to_numpy())


def least_squares(x, y):
    """(intercept, slope) of the least-squares line, from the first-order condition."""
    slope = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
    return y.mean() - slope * x.mean(), slope


def fit_line(x, y, lr, max_steps):
    """Fit y = a + b x by gradient descent on the mean squared error, from (0, 0)."""
    grad = lambda p: np.array([2 * (p[0] + p[1] * x - y).mean(), 2 * ((p[0] + p[1] * x - y) * x).mean()])
    return descend(grad, [0.0, 0.0], lr, tol=1e-10, max_steps=max_steps)


a, b = least_squares(years, log_revenue)
print(f"Least squares: slope {b:.5f}, growth {np.exp(b) - 1:.2%} a year")
