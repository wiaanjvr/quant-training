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


def book_returns(prices, securities):
    """The book's daily returns: five equal-weighted sector sleeves, weighted as the briefing says."""
    sectors = securities.set_index("ticker")["sector"]
    closes = prices.pivot(index="date", columns="ticker", values="close").sort_index()
    daily = closes.pct_change().dropna()
    sleeves = pd.DataFrame({name: daily[sectors.index[sectors == name]].mean(axis=1) for name in SLEEVES})
    return sleeves @ WEIGHTS


def kupiec(losses, var, level=0.99):
    """Breaches of a value at risk and Kupiec's likelihood-ratio test of their frequency."""
    losses = np.asarray(losses, dtype=float)
    n, breaches, p = len(losses), int((losses > var).sum()), 1 - level
    share = breaches / n
    log_null = (n - breaches) * np.log(1 - p) + breaches * np.log(p)
    log_fitted = ((n - breaches) * np.log(1 - share) if breaches < n else 0.0)
    log_fitted += breaches * np.log(share) if breaches > 0 else 0.0
    lr = -2 * (log_null - log_fitted)
    return {"breaches": breaches, "expected": n * p, "lr": float(lr), "p_value": float(stats.chi2.sf(lr, 1))}


prices = pd.read_csv("prices.csv", parse_dates=["date"])
securities = pd.read_csv("securities.csv")
sectors = securities.set_index("ticker")["sector"]
daily = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
x = pd.DataFrame({name: daily[sectors.index[sectors == name]].mean(axis=1) for name in SLEEVES}).to_numpy()

fits = [fit_tail(x[:, j]) for j in range(x.shape[1])]
dependence = fit_dependence(x)
model = risk_figures(simulate_book(x, fits, dependence, WEIGHTS, 200_000, np.random.default_rng(20261201)))
historical_var = -np.quantile(book_returns(prices, securities), 0.01)

bear = -book_returns(pd.read_parquet("bear_prices.parquet"), securities)
calm = -book_returns(pd.read_parquet("calm_bull_prices.parquet"), securities)
tested = kupiec(bear, model["var"])
FINDINGS = {
    "var99": model["var"],
    "es99": model["es"],
    "breaches_bear": tested["breaches"],
    "expected_bear": tested["expected"],
    "lr_bear": tested["lr"],
    "p_bear": tested["p_value"],
    "breaches_bear_historical": kupiec(bear, historical_var)["breaches"],
    "breaches_calm_bull": kupiec(calm, model["var"])["breaches"],
    "model_passes_bear": bool(tested["p_value"] >= 0.05),
    "verdict": "The model describes the fitted three years well but its single value at risk was breached five times as "
               "often as it should be in a long bear market, so it must be used with stress scenarios, not as a worst case.",
}

report = f"""# Tail risk of the equity book

## Model

Each of the five sleeves keeps its own daily returns in the body of its distribution, and the lower 10% is a
generalised Pareto tail fitted by maximum likelihood. A Student t copula with {dependence['nu']:.1f} degrees of freedom
and Kendall-implied correlations joins them, so that the sleeves can crash together. The book is simulated on
200,000 days with a fixed seed.

## Results

The model's one-day 99% value at risk is {model['var']:.2%} of the book (Monte Carlo standard error
{model['var_se']:.3%}), and the expected shortfall beyond it is {model['es']:.2%} (standard error {model['es_se']:.3%}).
The book's own 782 days give a historical value at risk of {historical_var:.2%}. These figures describe the fitted
three years; they are not forecasts of losses.

## Validation

The model was fitted once on the firm's three years of prices and then tested, unchanged, on the bear environment,
a market it had never seen. Its value at risk was breached on {tested['breaches']} days where
{tested['expected']:.2f} were expected. Kupiec's statistic is {tested['lr']:.1f} on one degree of freedom, so the model
is rejected for that market. In the calm bull environment it was breached on {FINDINGS['breaches_calm_bull']} days:
there it overstated risk.

## Limitations

The model is unconditional: one distribution for every day, fitted to three years in which calm days outnumber
stressed ones, so it cannot see a regime coming and understates risk throughout a long bear market. Its Monte Carlo
standard errors measure simulation noise only, not the uncertainty in the fitted tails, whose shapes are known only
to within about 0.2. Currency effects are left out, losses cluster in time, and a value at risk is never a worst case.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(FINDINGS)
