import numpy as np
import pandas as pd
from scipy import optimize, stats

SLEEVES = ("Financials", "Technology", "Energy", "Real Estate", "Utilities")


def negloglik(params, y):
    xi, sigma = params
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    if abs(xi) < 1e-12:
        return len(y) * np.log(sigma) + y.sum() / sigma
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def fit_tail(returns, tail_fraction=0.10):
    """GPD fit, by maximum likelihood, to the losses above their (1 - tail_fraction) quantile."""
    losses = -np.asarray(returns, dtype=float)
    threshold = np.quantile(losses, 1 - tail_fraction)
    y = losses[losses > threshold] - threshold
    shape, _, scale = stats.genpareto.fit(y, floc=0)
    best = optimize.minimize(negloglik, [shape, scale], args=(y,), method="Nelder-Mead",
                             options={"xatol": 1e-12, "fatol": 1e-12, "maxiter": 20_000})
    xi, sigma = best.x
    steps = np.array([1e-4 * max(abs(xi), 0.01), 1e-4 * sigma])
    hessian = np.zeros((2, 2))
    for i in range(2):
        for j in range(2):
            def shifted(a, b):
                point = best.x.copy()
                point[i] += a
                point[j] += b
                return negloglik(point, y)
            hessian[i, j] = (shifted(steps[i], steps[j]) - shifted(steps[i], -steps[j])
                             - shifted(-steps[i], steps[j]) + shifted(-steps[i], -steps[j])) / (4 * steps[i] * steps[j])
    return {"threshold": float(threshold), "xi": float(xi), "sigma": float(sigma),
            "se_xi": float(np.sqrt(np.linalg.inv(hessian)[0, 0])), "n_exceed": int(len(y)), "n": int(len(losses)),
            "loglik": float(-best.fun), "loglik_exponential": float(-len(y) * np.log(y.mean()) - len(y))}


def marginal_quantile(returns, fit, u):
    """Empirical quantiles in the body, the fitted GPD tail below the tail probability."""
    probabilities = np.atleast_1d(np.asarray(u, dtype=float))
    out = np.quantile(np.asarray(returns, dtype=float), probabilities).astype(float)
    p_tail = fit["n_exceed"] / fit["n"]
    tail = probabilities < p_tail
    if abs(fit["xi"]) < 1e-12:
        loss = fit["threshold"] - fit["sigma"] * np.log(probabilities[tail] / p_tail)
    else:
        loss = fit["threshold"] + fit["sigma"] / fit["xi"] * ((probabilities[tail] / p_tail) ** (-fit["xi"]) - 1)
    out[tail] = -loss
    return out


# Part 2: fit_dependence, simulate_book, risk_figures, stress_probability and FINDINGS.
WEIGHTS = np.array([0.25, 0.25, 0.20, 0.15, 0.15])
