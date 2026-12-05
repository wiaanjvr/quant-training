import numpy as np
import pandas as pd
from scipy import optimize, stats

ONE_IN_FIFTY_YEARS = 1 - 1 / (50 * 252)


def negloglik(params, y):
    xi, sigma = params
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    if abs(xi) < 1e-12:
        return len(y) * np.log(sigma) + y.sum() / sigma
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def gpd_fit(y):
    """Maximum likelihood shape and scale of a generalised Pareto distribution."""
    shape, _, scale = stats.genpareto.fit(y, floc=0)
    best = optimize.minimize(negloglik, [shape, scale], args=(y,), method="Nelder-Mead",
                             options={"xatol": 1e-12, "fatol": 1e-12, "maxiter": 20_000})
    return best.x


def var_from_fit(threshold, xi, sigma, n, n_exceed, q):
    if abs(xi) < 1e-12:
        return float(threshold - sigma * np.log(n / n_exceed * (1 - q)))
    return threshold + sigma / xi * ((n / n_exceed * (1 - q)) ** (-xi) - 1)


def tail_loss(losses, threshold, q):
    """Peaks-over-threshold value at risk at level q, with the fitted shape and scale."""
    x = np.asarray(losses, dtype=float)
    y = x[x > threshold] - threshold
    xi, sigma = gpd_fit(y)
    return {"var": float(var_from_fit(threshold, xi, sigma, len(x), len(y), q)), "xi": float(xi),
            "sigma": float(sigma), "n_exceed": int(len(y))}


def tail_loss_interval(losses, threshold, q, n_boot, level, rng):
    """Bootstrap percentile interval for the value at risk, resampling the exceedances."""
    x = np.asarray(losses, dtype=float)
    y = x[x > threshold] - threshold
    values = np.empty(n_boot)
    for b in range(n_boot):
        xi, sigma = gpd_fit(y[rng.integers(0, len(y), len(y))])
        values[b] = var_from_fit(threshold, xi, sigma, len(x), len(y), q)
    low, high = np.quantile(values, [(1 - level) / 2, (1 + level) / 2])
    return float(low), float(high)


level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().dropna()
losses = -returns.to_numpy()

threshold = float(np.quantile(losses, 0.95))
chosen = tail_loss(losses, threshold, ONE_IN_FIFTY_YEARS)
low, high = tail_loss_interval(losses, threshold, ONE_IN_FIFTY_YEARS, 500, 0.90, np.random.default_rng(20261201))
FINDINGS = {
    "threshold": threshold,
    "n_exceed": chosen["n_exceed"],
    "xi": chosen["xi"],
    "loss_50y": chosen["var"],
    "loss_50y_low": low,
    "loss_50y_high": high,
    "loss_50y_at_90": tail_loss(losses, np.quantile(losses, 0.90), ONE_IN_FIFTY_YEARS)["var"],
    "loss_50y_at_975": tail_loss(losses, np.quantile(losses, 0.975), ONE_IN_FIFTY_YEARS)["var"],
    "normal_50y": float(-(returns.mean() + returns.std(ddof=1) * stats.norm.ppf(1 - ONE_IN_FIFTY_YEARS))),
    "message": "Three years of data put a one-in-fifty-year daily loss somewhere between about 5% and 19%, centred "
               "near 9%; the data cannot narrow that, so we will show you what a loss across that range would do.",
}
print({key: (round(value, 4) if isinstance(value, float) else value) for key, value in FINDINGS.items()})
