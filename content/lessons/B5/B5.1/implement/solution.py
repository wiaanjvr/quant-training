import math

import numpy as np
import pandas as pd
from scipy import optimize, stats


def normal_fit(x):
    """Maximum likelihood for a normal: the mean, sigma dividing by n, and standard errors from the information."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    mu, sigma = x.mean(), x.std()                     # ddof=0: the MLE divides by n
    return {"mu": float(mu), "sigma": float(sigma), "loglik": float(stats.norm.logpdf(x, mu, sigma).sum()),
            "se_mu": float(sigma / math.sqrt(n)), "se_sigma": float(sigma / math.sqrt(2 * n))}


def exponential_fit(waits):
    """Maximum likelihood for an exponential waiting time: the rate is one over the mean wait."""
    waits = np.asarray(waits, dtype=float)
    n = len(waits)
    rate = 1 / waits.mean()
    return {"rate": float(rate), "loglik": float(n * math.log(rate) - rate * waits.sum()),
            "rate_se": float(rate / math.sqrt(n))}


def t_fit(x):
    """Maximum likelihood for a Student t (df, loc, scale), with df between 1 and 1000."""
    x = np.asarray(x, dtype=float)

    def negloglik(p):                                 # p = (log df, loc, log scale)
        return -stats.t.logpdf(x, math.exp(p[0]), p[1], math.exp(p[2])).sum()

    start = [math.log(5.0), float(np.median(x)), math.log(x.std())]
    res = optimize.minimize(negloglik, start, method="L-BFGS-B",
                            bounds=[(0.0, math.log(1000.0)), (None, None), (None, None)])
    df, loc, scale = math.exp(res.x[0]), float(res.x[1]), math.exp(res.x[2])
    return {"df": df, "loc": loc, "scale": scale, "loglik": float(stats.t.logpdf(x, df, loc, scale).sum())}


def hessian_se(negloglik, theta):
    """Standard errors from the observed information: the inverse of a central-difference Hessian at theta."""
    theta = np.asarray(theta, dtype=float)
    steps = 1e-4 * np.maximum(np.abs(theta), 1e-8)    # proportional to each parameter's size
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


level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().dropna().to_numpy()

normal = normal_fit(returns)
t = t_fit(returns)
se = hessian_se(lambda p: -stats.t.logpdf(returns, p[0], p[1], p[2]).sum(), [t["df"], t["loc"], t["scale"]])
print("normal:", {key: round(value, 6) for key, value in normal.items()})
print("t:", {key: round(value, 6) for key, value in t.items()})
print("t standard errors (df, loc, scale):", se.round(6))
