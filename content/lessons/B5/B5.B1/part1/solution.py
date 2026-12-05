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


def test_tail_by_hand():
    fit = {"threshold": 0.02, "xi": 0.25, "sigma": 0.01, "n_exceed": 10, "n": 100}
    got = marginal_quantile(np.linspace(-0.05, 0.05, 101), fit, np.array([0.05]))
    assert np.isclose(got[0], -(0.02 + 0.01 / 0.25 * (2**0.25 - 1)))


def test_tail_falls_below_threshold():
    fit = {"threshold": 0.02, "xi": 0.25, "sigma": 0.01, "n_exceed": 10, "n": 100}
    got = marginal_quantile(np.linspace(-0.05, 0.05, 101), fit, np.array([0.001, 0.01, 0.099]))
    assert np.all(got < -0.02) and np.all(np.diff(got) > 0)


def test_body_is_the_data():
    data = np.linspace(-0.05, 0.05, 101)
    fit = {"threshold": 0.04, "xi": 0.2, "sigma": 0.01, "n_exceed": 10, "n": 101}
    assert np.allclose(marginal_quantile(data, fit, np.array([0.5, 0.9])), np.quantile(data, [0.5, 0.9]))


prices = pd.read_csv("prices.csv", parse_dates=["date"])
sectors = pd.read_csv("securities.csv").set_index("ticker")["sector"]
returns = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
sleeves = pd.DataFrame({name: returns[sectors.index[sectors == name]].mean(axis=1) for name in SLEEVES})

fits = {name: fit_tail(sleeves[name]) for name in SLEEVES}
lr = {name: 2 * (fit["loglik"] - fit["loglik_exponential"]) for name, fit in fits.items()}
p = {name: float(stats.chi2.sf(value, 1)) for name, value in lr.items()}
FINDINGS = {
    "xi_min": min(fit["xi"] for fit in fits.values()),
    "xi_max": max(fit["xi"] for fit in fits.values()),
    "xi_technology": fits["Technology"]["xi"],
    "se_xi_technology": fits["Technology"]["se_xi"],
    "lr_technology": lr["Technology"],
    "p_technology": p["Technology"],
    "rejections": sum(value < 0.05 for value in p.values()),
    "tail_note": "Only Technology's tail is clearly fatter than exponential; with 79 exceedances per sleeve the shapes "
                 "are uncertain, so the fits describe three years and cannot show how extreme a future loss can be.",
}
print(FINDINGS)
