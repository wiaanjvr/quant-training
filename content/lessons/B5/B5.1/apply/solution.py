import math

import numpy as np
import pandas as pd
from scipy import optimize, stats


def t_negloglik(theta, x):
    """Negative log-likelihood of a Student t with theta = (df, loc, scale)."""
    return -stats.t.logpdf(x, theta[0], theta[1], theta[2]).sum()


def t_fit(x):
    """Maximum likelihood for a Student t, df within [1, 1000], optimised over (log df, loc, log scale)."""
    res = optimize.minimize(lambda p: t_negloglik([math.exp(p[0]), p[1], math.exp(p[2])], x),
                            [math.log(5.0), float(np.median(x)), math.log(x.std())], method="L-BFGS-B",
                            bounds=[(0.0, math.log(1000.0)), (None, None), (None, None)])
    return np.array([math.exp(res.x[0]), res.x[1], math.exp(res.x[2])])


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


def compare_models(returns):
    """Normal against Student t by maximum likelihood: fits, likelihood ratio, AIC, BIC and 0.1% quantiles."""
    x = np.asarray(returns, dtype=float)
    n = len(x)
    mu, sigma = x.mean(), x.std()                                   # the normal's MLE divides by n
    loglik_normal = float(stats.norm.logpdf(x, mu, sigma).sum())
    theta = t_fit(x)
    loglik_t = -float(t_negloglik(theta, x))
    df_se = float(hessian_se(lambda p: t_negloglik(p, x), theta)[0])
    return {
        "loglik_normal": loglik_normal, "loglik_t": loglik_t,
        "df": float(theta[0]), "loc": float(theta[1]), "scale": float(theta[2]), "df_se": df_se,
        "lr": 2 * (loglik_t - loglik_normal),
        "aic_normal": 2 * 2 - 2 * loglik_normal, "aic_t": 2 * 3 - 2 * loglik_t,
        "bic_normal": 2 * math.log(n) - 2 * loglik_normal, "bic_t": 3 * math.log(n) - 2 * loglik_t,
        "q001_normal": float(stats.norm.ppf(0.001, mu, sigma)),
        "q001_t": float(stats.t.ppf(0.001, *theta)),
    }


level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().dropna().to_numpy()
index = compare_models(returns)

closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
shares = closes.pct_change().dropna()
prefer = 0
for ticker in shares.columns:
    fit = compare_models(shares[ticker])
    prefer += int(fit["bic_t"] < fit["bic_normal"])

FINDINGS = {
    "lr": index["lr"],
    "bic_gap": index["bic_normal"] - index["bic_t"],
    "df": index["df"],
    "df_se": index["df_se"],
    "q001_normal": index["q001_normal"],
    "q001_t": index["q001_t"],
    "q001_data": float(np.quantile(returns, 0.001)),
    "shares_preferring_t": prefer,
    "prefer_t": index["bic_t"] < index["bic_normal"],
    "explanation": "The Student t beats the normal by a likelihood ratio of about 116 and by 109 on BIC, and every share "
                   "agrees; its one-in-a-thousand-day loss is about 1.8 times the normal's. The comparison is between two "
                   "families fitted to three years of days treated as independent, so it cannot show that the t is the "
                   "right model, only that it is far less wrong than the normal.",
}
print({key: (round(value, 4) if isinstance(value, float) else value) for key, value in FINDINGS.items()})
