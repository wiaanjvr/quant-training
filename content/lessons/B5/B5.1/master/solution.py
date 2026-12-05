import math

import numpy as np
import pandas as pd
from scipy import optimize, stats


def exceedance_gaps(returns, threshold):
    """Business days between consecutive days whose return is at or below the threshold."""
    days = np.flatnonzero(np.asarray(returns, dtype=float) <= threshold)
    return np.diff(days).astype(float)


def weibull_negloglik(theta, t):
    """Negative log-likelihood of a Weibull with theta = (shape, scale) and location zero."""
    shape, scale = theta
    scaled = t / scale
    return -np.sum(np.log(shape / scale) + (shape - 1) * np.log(scaled) - scaled**shape)


def hessian_se(negloglik, theta):
    """Square roots of the diagonal of the inverse central-difference Hessian."""
    theta = np.asarray(theta, dtype=float)
    steps = 1e-4 * np.maximum(np.abs(theta), 1e-8)
    k = len(theta)
    H = np.empty((k, k))
    for i in range(k):
        for j in range(k):
            def at(a, b):
                point = theta.copy()
                point[i] += a * steps[i]
                point[j] += b * steps[j]
                return negloglik(point)
            H[i, j] = (at(1, 1) - at(1, -1) - at(-1, 1) + at(-1, -1)) / (4 * steps[i] * steps[j])
    return np.sqrt(np.diag(np.linalg.inv(H)))


def duration_test(gaps):
    """Exponential (memoryless waits) against Weibull: fits, standard errors, likelihood ratio and AIC."""
    t = np.asarray(gaps, dtype=float)
    n = len(t)
    rate = float(1 / t.mean())
    loglik_exponential = float(n * math.log(rate) - rate * t.sum())

    # For a fixed shape the best scale is (mean of t^shape)^(1/shape): maximise the profile over the shape alone.
    def profile(log_shape):
        shape = math.exp(log_shape)
        scale = np.mean(t**shape) ** (1 / shape)
        return weibull_negloglik((shape, scale), t)

    best = optimize.minimize_scalar(profile, bounds=(math.log(0.05), math.log(20.0)), method="bounded",
                                    options={"xatol": 1e-12})
    shape = math.exp(best.x)
    scale = float(np.mean(t**shape) ** (1 / shape))
    loglik_weibull = -float(weibull_negloglik((shape, scale), t))
    shape_se = float(hessian_se(lambda p: weibull_negloglik(p, t), [shape, scale])[0])
    lr = 2 * (loglik_weibull - loglik_exponential)
    return {"rate": rate, "rate_se": rate / math.sqrt(n), "shape": shape, "shape_se": shape_se, "scale": scale,
            "loglik_exponential": loglik_exponential, "loglik_weibull": loglik_weibull, "lr": lr,
            "p_value": float(stats.chi2.sf(lr, 1)),
            "aic_exponential": 2 - 2 * loglik_exponential, "aic_weibull": 4 - 2 * loglik_weibull}


level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().dropna().to_numpy()
gaps = exceedance_gaps(returns, -0.015)
test = duration_test(gaps)

FINDINGS = {
    "exceedances": len(gaps) + 1,
    "mean_gap": float(gaps.mean()),
    "rate": test["rate"],
    "rate_se": test["rate_se"],
    "shape": test["shape"],
    "shape_se": test["shape_se"],
    "lr": test["lr"],
    "p_value": test["p_value"],
    "clustered": bool(test["p_value"] < 0.05 and test["shape"] < 1),
    "short_gap_share": float((gaps <= 5).mean()),
    "short_gap_exponential": float(1 - math.exp(-test["rate"] * 5)),
    "caveat": "Three years give only 49 gaps, the waits are whole business days, and the time before the first and after "
              "the last bad day is not used. Most of the clustering is the bear and high-volatility spells, so this "
              "describes how the past three years behaved, not when the next bad day will come.",
}
print({key: (round(value, 4) if isinstance(value, float) else value) for key, value in FINDINGS.items()})
