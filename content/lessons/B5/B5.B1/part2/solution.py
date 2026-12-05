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


WEIGHTS = np.array([0.25, 0.25, 0.20, 0.15, 0.15])


def kendall_correlation(x):
    assets = x.shape[1]
    corr = np.eye(assets)
    for i in range(assets):
        for j in range(i + 1, assets):
            corr[i, j] = corr[j, i] = np.sin(np.pi / 2 * stats.kendalltau(x[:, i], x[:, j])[0])
    values, vectors = np.linalg.eigh(corr)
    if values.min() < 1e-8:                                   # B1.6's repair
        rebuilt = vectors @ np.diag(np.maximum(values, 1e-8)) @ vectors.T
        scale = np.sqrt(np.diag(rebuilt))
        corr = rebuilt / np.outer(scale, scale)
    return corr


def t_copula_loglik(uniforms, corr, nu):
    points = stats.t.ppf(uniforms, nu)
    joint = stats.multivariate_t(loc=np.zeros(points.shape[1]), shape=corr, df=nu).logpdf(points)
    return float(np.sum(joint - stats.t.logpdf(points, nu).sum(axis=1)))


def fit_dependence(returns):
    """Kendall-implied correlation (repaired if needed) and the t copula's degrees of freedom by maximum likelihood."""
    x = np.asarray(returns, dtype=float)
    uniforms = np.column_stack([stats.rankdata(x[:, j]) for j in range(x.shape[1])]) / (len(x) + 1)
    corr = kendall_correlation(x)
    best = optimize.minimize_scalar(lambda log_nu: -t_copula_loglik(uniforms, corr, np.exp(log_nu)),
                                    bounds=(np.log(2), np.log(200)), method="bounded", options={"xatol": 1e-9})
    return {"corr": corr, "nu": float(np.exp(best.x))}


def book_from_normals(returns, fits, dependence, weights, normals, rng):
    """Book returns from independent standard normals: correlate, divide by one shared chi-square per row, marginals."""
    x = np.asarray(returns, dtype=float)
    nu = dependence["nu"]
    correlated = normals @ np.linalg.cholesky(dependence["corr"]).T
    shared = rng.chisquare(nu, size=(len(normals), 1))
    uniforms = stats.t.cdf(correlated / np.sqrt(shared / nu), nu)
    sleeves = np.column_stack([marginal_quantile(x[:, j], fits[j], uniforms[:, j]) for j in range(x.shape[1])])
    return sleeves @ weights


def simulate_book(returns, fits, dependence, weights, n, rng):
    """n simulated daily book returns from the t copula and the fitted marginals."""
    normals = rng.standard_normal((n, np.asarray(returns).shape[1]))
    return book_from_normals(returns, fits, dependence, weights, normals, rng)


def risk_figures(book, level=0.99):
    """Value at risk and expected shortfall, with standard errors from 50 batches."""
    book = np.asarray(book, dtype=float)

    def figures(values):
        cutoff = np.quantile(values, 1 - level)
        return -cutoff, -values[values <= cutoff].mean()

    var, es = figures(book)
    batches = np.array([figures(part) for part in np.array_split(book, 50)])
    se = batches.std(axis=0, ddof=1) / np.sqrt(len(batches))
    return {"var": float(var), "es": float(es), "var_se": float(se[0]), "es_se": float(se[1])}


def stress_probability(returns, fits, dependence, weights, loss, n, rng, shift=1.75):
    """P(book loss > loss) by importance sampling: independent normals shifted towards the book's losses."""
    direction = np.linalg.cholesky(dependence["corr"]).T @ weights
    delta = -shift * direction / np.linalg.norm(direction)
    normals = rng.standard_normal((n, len(delta))) + delta
    weight = np.exp(-normals @ delta + delta @ delta / 2)
    book = book_from_normals(returns, fits, dependence, weights, normals, rng)
    values = (book <= -loss) * weight
    return float(values.mean()), float(values.std(ddof=1) / np.sqrt(n))


prices = pd.read_csv("prices.csv", parse_dates=["date"])
sectors = pd.read_csv("securities.csv").set_index("ticker")["sector"]
returns = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
sleeves = pd.DataFrame({name: returns[sectors.index[sectors == name]].mean(axis=1) for name in SLEEVES})
x = sleeves.to_numpy()

fits = [fit_tail(x[:, j]) for j in range(x.shape[1])]
dependence = fit_dependence(x)
model = risk_figures(simulate_book(x, fits, dependence, WEIGHTS, 200_000, np.random.default_rng(20261201)))

normals = np.random.default_rng(20261201).standard_normal((200_000, 5)) @ np.linalg.cholesky(dependence["corr"]).T
gaussian = np.column_stack([marginal_quantile(x[:, j], fits[j], stats.norm.cdf(normals[:, j])) for j in range(5)]) @ WEIGHTS
history = x @ WEIGHTS
p, se = stress_probability(x, fits, dependence, WEIGHTS, 0.05, 200_000, np.random.default_rng(20261201))

FINDINGS = {
    "nu": dependence["nu"],
    "var99": model["var"],
    "es99": model["es"],
    "var99_se": model["var_se"],
    "es99_se": model["es_se"],
    "var99_gaussian": float(-np.quantile(gaussian, 0.01)),
    "var99_historical": float(-np.quantile(history, 0.01)),
    "p_loss_5pct": p,
    "p_loss_5pct_se": se,
    "efficiency": float(p * (1 - p) / 200_000 / se**2),
    "model_note": "The simulation captures fat tails in each sleeve and sleeves crashing together, but it assumes every "
                  "day is drawn from one unchanging model fitted to three years, so it cannot see regimes or clustering.",
}
print(FINDINGS)
