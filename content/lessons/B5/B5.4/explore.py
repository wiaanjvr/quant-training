# Explore: one population. Nothing here is graded.
import numpy as np
import pandas as pd

table = pd.read_csv("review_table.csv")                  # manager, months, alpha, alpha_se (annual, net of fees)
alpha, se = table["alpha"].to_numpy(), table["alpha_se"].to_numpy()


def marginal(tau):
    """Each record is N(mu, se^2 + tau^2) once the true alphas are integrated out; mu is profiled out."""
    v = se**2 + tau**2
    mu = np.sum(alpha / v) / np.sum(1 / v)
    return mu, -0.5 * np.sum(np.log(2 * np.pi * v) + (alpha - mu) ** 2 / v)


grid = np.arange(0, 0.06 + 1e-12, 0.0001)
profile = np.array([marginal(t)[1] for t in grid])
tau_hat = grid[profile.argmax()]
mu_hat = marginal(tau_hat)[0]
weight = se**2 / (se**2 + tau_hat**2)                    # weight on the group mean
table["pooled"] = weight * mu_hat + (1 - weight) * alpha

print(f"mu {mu_hat:.4f}, tau {tau_hat:.4f}, max log-likelihood {profile.max():.3f}")
print(table.sort_values("pooled", ascending=False)[["manager", "months", "alpha", "alpha_se", "pooled"]].round(4).to_string(index=False))

rng = np.random.default_rng(20261250)                    # for the Kittiwake check
