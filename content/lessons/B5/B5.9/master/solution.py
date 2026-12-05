import numpy as np
import pandas as pd
from scipy import optimize, stats

SLEEVES = ("Financials", "Real Estate", "Industrials", "Consumer Discretionary")


def kendall_correlation(x):
    assets = x.shape[1]
    corr = np.eye(assets)
    for i in range(assets):
        for j in range(i + 1, assets):
            corr[i, j] = corr[j, i] = np.sin(np.pi / 2 * stats.kendalltau(x[:, i], x[:, j])[0])
    return corr


def repaired(corr, floor=1e-8):
    """B1.6's repair: raise small eigenvalues to the floor, rebuild, rescale to a unit diagonal."""
    values, vectors = np.linalg.eigh(corr)
    if values.min() >= floor:
        return corr
    rebuilt = vectors @ np.diag(np.maximum(values, floor)) @ vectors.T
    scale = np.sqrt(np.diag(rebuilt))
    return rebuilt / np.outer(scale, scale)


def simulate_sleeves(returns, nu, n_sims, rng):
    """Daily returns simulated from a Gaussian (nu None) or t copula with each sleeve's empirical marginal."""
    x = np.asarray(returns, dtype=float)
    lower = np.linalg.cholesky(repaired(kendall_correlation(x)))
    normals = rng.standard_normal((n_sims, x.shape[1])) @ lower.T
    if nu is None:
        uniforms = stats.norm.cdf(normals)
    else:
        uniforms = stats.t.cdf(normals / np.sqrt(rng.chisquare(nu, size=(n_sims, 1)) / nu), nu)
    return np.column_stack([np.quantile(x[:, j], uniforms[:, j]) for j in range(x.shape[1])])


def t_copula_loglik(uniforms, corr, nu):
    points = stats.t.ppf(uniforms, nu)
    joint = stats.multivariate_t(loc=np.zeros(points.shape[1]), shape=corr, df=nu).logpdf(points)
    return float(np.sum(joint - stats.t.logpdf(points, nu).sum(axis=1)))


prices = pd.read_csv("prices.csv", parse_dates=["date"])
sectors = pd.read_csv("securities.csv").set_index("ticker")["sector"]
returns = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
sleeves = pd.DataFrame({name: returns[sectors.index[sectors == name]].mean(axis=1) for name in SLEEVES})
x = sleeves.to_numpy()
weights = np.full(4, 0.25)

uniforms = sleeves.rank().to_numpy() / (len(sleeves) + 1)
corr = kendall_correlation(x)
nu = float(np.exp(optimize.minimize_scalar(lambda log_nu: -t_copula_loglik(uniforms, corr, np.exp(log_nu)),
                                           bounds=(np.log(2), np.log(200)), method="bounded",
                                           options={"xatol": 1e-9}).x))
cutoffs = np.quantile(x, 0.05, axis=0)


def summary(days):
    book = days @ weights
    cutoff = np.quantile(book, 0.01)
    crashes = np.mean(np.all(days <= cutoffs, axis=1)) * len(sleeves)
    return crashes, -cutoff, -book[book <= cutoff].mean()


history = summary(x)
gaussian = summary(simulate_sleeves(sleeves, None, 1_000_000, np.random.default_rng(20261201)))
student = summary(simulate_sleeves(sleeves, nu, 1_000_000, np.random.default_rng(20261201)))
FINDINGS = {
    "nu": nu,
    "crash_days_observed": int(np.all(uniforms <= 0.05, axis=1).sum()),
    "crash_days_gaussian": float(gaussian[0]),
    "crash_days_t": float(student[0]),
    "var99_historical": float(history[1]),
    "var99_gaussian": float(gaussian[1]),
    "var99_t": float(student[1]),
    "es99_historical": float(history[2]),
    "es99_t": float(student[2]),
    "conclusion": "Both copulas understate how often the four sleeves crash together, the Gaussian far more than the t; "
                  "stress scenarios should be built from the stressed days themselves, with the t copula as the better model.",
}
print(FINDINGS)
