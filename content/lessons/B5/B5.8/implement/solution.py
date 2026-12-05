import numpy as np
import pandas as pd
from scipy import optimize, stats


def negloglik(params, y):
    """Negative GPD log-likelihood; infinite outside the parameter space and the support."""
    xi, sigma = params
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    if abs(xi) < 1e-12:
        return len(y) * np.log(sigma) + y.sum() / sigma
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def gpd_fit(exceedances):
    """Maximum likelihood GPD fit with standard errors from the observed information."""
    y = np.asarray(exceedances, dtype=float)
    shape, _, scale = stats.genpareto.fit(y, floc=0)
    best = optimize.minimize(negloglik, [shape, scale], args=(y,), method="Nelder-Mead",
                             options={"xatol": 1e-13, "fatol": 1e-13, "maxiter": 20_000})
    estimate = best.x
    steps = np.array([1e-4 * max(abs(estimate[0]), 0.01), 1e-4 * estimate[1]])
    hessian = np.zeros((2, 2))
    for i in range(2):
        for j in range(2):
            def shifted(a, b):
                point = estimate.copy()
                point[i] += a
                point[j] += b
                return negloglik(point, y)
            hessian[i, j] = (shifted(steps[i], steps[j]) - shifted(steps[i], -steps[j])
                             - shifted(-steps[i], steps[j]) + shifted(-steps[i], -steps[j])) / (4 * steps[i] * steps[j])
    se = np.sqrt(np.diag(np.linalg.inv(hessian)))
    return {"xi": float(estimate[0]), "sigma": float(estimate[1]), "se_xi": float(se[0]), "se_sigma": float(se[1]),
            "loglik": float(-best.fun)}


def pot_var(threshold, xi, sigma, n, n_exceed, q):
    """Value at risk at level q from a GPD fitted to the exceedances over the threshold."""
    if abs(xi) < 1e-12:
        return float(threshold - sigma * np.log(n / n_exceed * (1 - q)))
    return float(threshold + sigma / xi * ((n / n_exceed * (1 - q)) ** (-xi) - 1))


def pot_es(threshold, xi, sigma, n, n_exceed, q):
    """Expected shortfall beyond the value at risk, for xi < 1."""
    if xi >= 1:
        return float("inf")
    if abs(xi) < 1e-12:
        return float(pot_var(threshold, 0.0, sigma, n, n_exceed, q) + sigma)
    return float((pot_var(threshold, xi, sigma, n, n_exceed, q) + sigma - xi * threshold) / (1 - xi))


def gev_fit(maxima):
    """Maximum likelihood GEV fit: scipy's fit polished by a tight optimiser (its own tolerances can stop it short of
    the maximum), with the shape returned in the convention where a fat tail has xi > 0."""
    m = np.asarray(maxima, dtype=float)

    def gev_negloglik(params):
        c, mu, sigma = params
        return np.inf if sigma <= 0 else -stats.genextreme.logpdf(m, c, mu, sigma).sum()

    best = optimize.minimize(gev_negloglik, stats.genextreme.fit(m), method="Nelder-Mead",
                             options={"xatol": 1e-13, "fatol": 1e-13, "maxiter": 20_000})
    scipy_c, mu, sigma = best.x
    return {"xi": float(-scipy_c), "mu": float(mu), "sigma": float(sigma)}


level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
losses = -level.pct_change().dropna()
threshold = np.quantile(losses, 0.95)
exceedances = (losses[losses > threshold] - threshold).to_numpy()
fit = gpd_fit(exceedances)
print(f"threshold {threshold:.5f}, {len(exceedances)} exceedances: xi {fit['xi']:.3f} (se {fit['se_xi']:.3f}), "
      f"sigma {fit['sigma']:.5f} (se {fit['se_sigma']:.5f})")
for q in (0.99, 0.999):
    args = (threshold, fit["xi"], fit["sigma"], len(losses), len(exceedances), q)
    print(f"  {q:.1%}: VaR {pot_var(*args):.4f}, ES {pot_es(*args):.4f}")
monthly = losses.groupby(losses.index.to_period("M")).max()
print(f"GEV on {len(monthly)} monthly maxima: xi {gev_fit(monthly)['xi']:.3f}")
