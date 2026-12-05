# Explore: likelihoods for the index's daily returns. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import optimize, stats

level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().dropna().to_numpy()        # 782 daily simple returns
n = len(returns)

# Normal: the MLE in closed form (sigma divides by n)
mu_hat, sigma_hat = returns.mean(), returns.std()
loglik_normal = stats.norm.logpdf(returns, mu_hat, sigma_hat).sum()


def t_negloglik(theta, x):
    """Negative log-likelihood of a Student t, theta = (df, loc, scale) in scipy's order."""
    df, loc, scale = theta
    return -stats.t.logpdf(x, df, loc, scale).sum()


# The t: maximise over (loc, log scale, log df) so that scale and df stay positive
res = optimize.minimize(lambda p: t_negloglik([np.exp(p[2]), p[0], np.exp(p[1])], returns),
                        [np.median(returns), np.log(returns.std()), np.log(5.0)], method="Nelder-Mead",
                        options={"xatol": 1e-10, "fatol": 1e-10, "maxiter": 20_000})
t_hat = np.array([np.exp(res.x[2]), res.x[0], np.exp(res.x[1])])     # (df, loc, scale)
loglik_t = -res.fun


def hessian(f, theta, rel=1e-4):
    """Central-difference Hessian of f at theta, with steps proportional to each parameter's size."""
    theta = np.asarray(theta, dtype=float)
    h = rel * np.maximum(np.abs(theta), 1e-8)
    k = len(theta)
    H = np.empty((k, k))
    for i in range(k):
        for j in range(k):
            def at(a, b):
                t = theta.copy()
                t[i] += a * h[i]
                t[j] += b * h[j]
                return f(t)
            H[i, j] = (at(1, 1) - at(1, -1) - at(-1, 1) + at(-1, -1)) / (4 * h[i] * h[j])
    return H


print(f"{n} days. Normal: mu {mu_hat:.6f}, sigma {sigma_hat:.6f}, log L {loglik_normal:.2f}")
print(f"Student t: df {t_hat[0]:.3f}, loc {t_hat[1]:.6f}, scale {t_hat[2]:.6f}, log L {loglik_t:.2f}")
print(f"Likelihood ratio: {2 * (loglik_t - loglik_normal):.1f}")
