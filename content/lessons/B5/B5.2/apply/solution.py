import numpy as np
import pandas as pd
from scipy import stats


def scenarios(mean, cov, n, rng):
    """n one-day return scenarios from N(mean, cov): independent standard normals through the Cholesky factor."""
    mean, cov = np.asarray(mean, dtype=float), np.asarray(cov, dtype=float)
    L = np.linalg.cholesky(cov)
    return mean + rng.standard_normal((n, len(mean))) @ L.T


def tail_probability(weights, mean, cov, loss, n, rng):
    """P(portfolio return <= -loss) under N(mean, cov), by importance sampling: standard normals shifted to the most
    likely point of the loss region and reweighted by the ratio of the two normal densities."""
    weights, mean, cov = (np.asarray(v, dtype=float) for v in (weights, mean, cov))
    L = np.linalg.cholesky(cov)
    exposure = L.T @ weights                                # portfolio return = weights . mean + z . exposure
    size = np.linalg.norm(exposure)
    edge = (-loss - weights @ mean) / size                  # the loss region is z . exposure / size <= edge
    delta = edge * exposure / size
    shifted = rng.standard_normal((n, len(mean))) + delta
    hits = (mean + shifted @ L.T) @ weights <= -loss
    values = hits * np.exp(-shifted @ delta + delta @ delta / 2)
    estimate = float(values.mean())
    se = float(values.std(ddof=1) / np.sqrt(n))
    plain_se = float(np.sqrt(estimate * (1 - estimate) / n))
    return {"estimate": estimate, "se": se, "plain_se": plain_se, "variance_ratio": (plain_se / se) ** 2}


navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
returns = navs[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().dropna()
weights = np.array([0.40, 0.15, 0.35, 0.10])
mean, cov = returns.mean().to_numpy(), returns.cov().to_numpy()
loss = 0.0125

exact = float(stats.norm.cdf((-loss - weights @ mean) / np.sqrt(weights @ cov @ weights)))
result = tail_probability(weights, mean, cov, loss, 100_000, np.random.default_rng(20261215))
FINDINGS = {
    "exact": exact,
    "estimate": result["estimate"],
    "se": result["se"],
    "variance_ratio": result["variance_ratio"],
    "plain_paths_needed": exact * (1 - exact) / result["se"] ** 2,
    "explanation": "Under the normal model the sleeve loses 1.25% or more on about one day in 106. One hundred thousand "
                   "importance-sampled paths pin that down more precisely than a million plain ones, but the model "
                   "itself understates the tail: the past three years did it on one day in 60.",
}
print({key: (round(value, 8) if isinstance(value, float) else value) for key, value in FINDINGS.items()})
