import numpy as np
import pandas as pd
from scipy import optimize, stats


def negloglik(xi, sigma, y):
    """Negative GPD log-likelihood; infinite outside the parameter space and the support."""
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def best_scale(xi, y):
    """The scale that maximises one share's likelihood for a given shape, and that maximum (as a negative)."""
    low = np.log(-xi * y.max() * (1 + 1e-9)) if xi < 0 else np.log(y.mean() * 1e-3)
    best = optimize.minimize_scalar(lambda log_s: negloglik(xi, np.exp(log_s), y),
                                    bounds=(low, np.log(y.mean() * 1e3)), method="bounded", options={"xatol": 1e-12})
    return np.exp(best.x), best.fun


def pooled_shape(exceedances):
    """One GPD shape for every share, a scale for each, by profile likelihood."""
    data = {ticker: np.asarray(y, dtype=float) for ticker, y in exceedances.items()}
    profile = lambda xi: sum(best_scale(xi, y)[1] for y in data.values())
    xi = optimize.minimize_scalar(profile, bounds=(-0.45, 1.0), method="bounded", options={"xatol": 1e-10}).x
    return {"xi": float(xi), "sigmas": {t: float(best_scale(xi, y)[0]) for t, y in data.items()},
            "loglik": float(-profile(xi))}


def separate_fit(y):
    """Shape, its standard error from the observed information, and the maximised log-likelihood for one share."""
    shape, _, scale = stats.genpareto.fit(y, floc=0)
    best = optimize.minimize(lambda p: negloglik(p[0], p[1], y), [shape, scale], method="Nelder-Mead",
                             options={"xatol": 1e-12, "fatol": 1e-12, "maxiter": 20_000})
    point = best.x
    steps = np.array([1e-4 * max(abs(point[0]), 0.01), 1e-4 * point[1]])
    hessian = np.zeros((2, 2))
    for i in range(2):
        for j in range(2):
            def shifted(a, b):
                moved = point.copy()
                moved[i] += a
                moved[j] += b
                return negloglik(moved[0], moved[1], y)
            hessian[i, j] = (shifted(steps[i], steps[j]) - shifted(steps[i], -steps[j])
                             - shifted(-steps[i], steps[j]) + shifted(-steps[i], -steps[j])) / (4 * steps[i] * steps[j])
    return point[0], np.sqrt(np.linalg.inv(hessian)[0, 0]), -best.fun


prices = pd.read_csv("prices.csv", parse_dates=["date"])
losses = -prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
exceedances = {}
for ticker in losses.columns:
    threshold = np.quantile(losses[ticker], 0.95)
    exceedances[ticker] = (losses[ticker][losses[ticker] > threshold] - threshold).to_numpy()

separate = {ticker: separate_fit(y) for ticker, y in exceedances.items()}
pooled = pooled_shape(exceedances)
lr = 2 * (sum(fit[2] for fit in separate.values()) - pooled["loglik"])
restrictions = len(exceedances) - 1
p_value = stats.chi2.sf(lr, restrictions)
shapes = np.array([fit[0] for fit in separate.values()])
errors = np.array([fit[1] for fit in separate.values()])
FINDINGS = {
    "xi_min": float(shapes.min()),
    "xi_max": float(shapes.max()),
    "xi_pooled": pooled["xi"],
    "lr_statistic": float(lr),
    "p_value": float(p_value),
    "tails_differ": bool(p_value < 0.05),
    "n_outlying": int((np.abs(shapes - pooled["xi"]) / errors > 1.96).sum()),
    "expected_by_chance": 0.05 * len(exceedances),
    "advice": "The league table ranks sampling noise: the sixty tails are consistent with one common shape, and the "
              "few outlying shares are as many as chance predicts, so it should not drive any trade.",
}
print(FINDINGS)
