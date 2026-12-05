"""B5.8 Extreme value theory: every figure quoted in the lesson's prose, questions and debriefs.

Run with the sandbox interpreter: backend/sandbox/.venv/bin/python b5_8_figures.py
Losses are X = -r, the negative of the daily simple return, so that a large loss is a large positive number.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

D = Path(__file__).resolve().parents[3] / "v1" / "market"


def index_losses():
    level = pd.read_csv(D / "index.csv", parse_dates=["date"]).set_index("date")["level"]
    return -level.pct_change().dropna()


def gpd_negloglik(params, y):
    xi, sigma = params
    if sigma <= 0:
        return np.inf
    z = 1 + xi * y / sigma
    if np.any(z <= 0):
        return np.inf
    if abs(xi) < 1e-12:
        return len(y) * np.log(sigma) + y.sum() / sigma
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log(z).sum()


def gpd_fit(y):
    y = np.asarray(y, float)
    c, _, scale = stats.genpareto.fit(y, floc=0)
    res = optimize.minimize(gpd_negloglik, [c, scale], args=(y,), method="Nelder-Mead",
                            options={"xatol": 1e-13, "fatol": 1e-13, "maxiter": 20000})
    xi, sigma = res.x
    # observed information by central differences, steps 1e-4 of each parameter's size
    h = np.array([1e-4 * max(abs(xi), 0.01), 1e-4 * sigma])
    H = np.zeros((2, 2))
    for i in range(2):
        for j in range(2):
            def f(a, b):
                p = res.x.copy(); p[i] += a; p[j] += b
                return gpd_negloglik(p, y)
            H[i, j] = (f(h[i], h[j]) - f(h[i], -h[j]) - f(-h[i], h[j]) + f(-h[i], -h[j])) / (4 * h[i] * h[j])
    cov = np.linalg.inv(H)
    return dict(xi=xi, sigma=sigma, se_xi=np.sqrt(cov[0, 0]), se_sigma=np.sqrt(cov[1, 1]), loglik=-res.fun, cov=cov)


def gpd_information_exact(xi, sigma, y):
    """Analytic Hessian of the negative log-likelihood (for cross-checking the numerical one)."""
    y = np.asarray(y, float)
    z = 1 + xi * y / sigma
    # d/dxi and d/dsigma of nll = n log sigma + (1 + 1/xi) sum log z
    def nll(p):
        return gpd_negloglik(p, y)
    return None


def gev_fit(m):
    """Maximum likelihood GEV (lesson's xi = -scipy's c): scipy's fit polished by a tight Nelder-Mead."""
    m = np.asarray(m, float)
    start = stats.genextreme.fit(m)
    nll = lambda p: np.inf if p[2] <= 0 else -stats.genextreme.logpdf(m, *p).sum()
    res = optimize.minimize(nll, start, method="Nelder-Mead", options={"xatol": 1e-13, "fatol": 1e-13, "maxiter": 50000})
    p = res.x
    h = 1e-4 * np.abs(p)
    H = np.zeros((3, 3))
    for i in range(3):
        for j in range(3):
            def f(a, b):
                q = p.copy(); q[i] += a; q[j] += b
                return nll(q)
            H[i, j] = (f(h[i], h[j]) - f(h[i], -h[j]) - f(-h[i], h[j]) + f(-h[i], -h[j])) / (4 * h[i] * h[j])
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    return dict(xi=-p[0], mu=p[1], sigma=p[2], se_xi=se[0], loglik=-res.fun, loglik_default=-nll(start))


def pot_var(u, xi, sigma, n, nu, q):
    return u + sigma / xi * (((n / nu) * (1 - q)) ** (-xi) - 1)


def pot_es(u, xi, sigma, n, nu, q):
    v = pot_var(u, xi, sigma, n, nu, q)
    return (v + sigma - xi * u) / (1 - xi)


Q50Y = 1 - 1 / (50 * 252)

if __name__ == "__main__":
    x = index_losses()
    n = len(x)
    print("n", n, "worst loss", x.max(), x.idxmax().date(), "second", x.nlargest(3).round(4).to_dict())
    for q in (0.90, 0.95, 0.975):
        u = np.quantile(x, q)
        y = (x[x > u] - u).to_numpy()
        fit = gpd_fit(y)
        sc = stats.genpareto.fit(y, floc=0)
        print(f"u at {q}: {u:.5f}, N_u {len(y)}, xi {fit['xi']:.4f} (se {fit['se_xi']:.4f}, asymptotic (1+xi)/sqrt(n) {(1 + fit['xi']) / np.sqrt(len(y)):.4f}), "
              f"sigma {fit['sigma']:.6f} (se {fit['se_sigma']:.6f}), loglik {fit['loglik']:.4f}; scipy {sc[0]:.5f} {sc[2]:.6f}")
        for qq in (0.99, 0.999, Q50Y):
            print(f"    VaR {qq:.6f}: {pot_var(u, fit['xi'], fit['sigma'], n, len(y), qq):.5f}  ES {pot_es(u, fit['xi'], fit['sigma'], n, len(y), qq):.5f}")
    print("empirical 99%", np.quantile(x, 0.99), "99.9%", np.quantile(x, 0.999))
    mu, sd = (-x).mean(), (-x).std(ddof=1)
    print("normal 99%", -(mu + sd * stats.norm.ppf(0.01)), "99.9%", -(mu + sd * stats.norm.ppf(0.001)), "50y", -(mu + sd * stats.norm.ppf(1 - Q50Y)))
    # mean excess
    for q in (0.80, 0.85, 0.90, 0.95, 0.975):
        u = np.quantile(x, q)
        print(f"  mean excess at {q} (u {u:.4f}): {(x[x > u] - u).mean():.5f} (N {int((x > u).sum())})")
    # block maxima: monthly maxima of daily losses
    monthly = x.groupby(x.index.to_period("M")).max()
    c, loc, scale = stats.genextreme.fit(monthly.to_numpy())
    print(f"monthly maxima: {len(monthly)} blocks, scipy c {c:.4f} => xi {-c:.4f}, mu {loc:.5f}, sigma {scale:.5f}")
    print("  GEV 50-year monthly return level (1 - 1/600):", stats.genextreme.ppf(1 - 1 / 600, c, loc, scale),
          "10-year:", stats.genextreme.ppf(1 - 1 / 120, c, loc, scale))
    # scipy's default fit stops early on these 36 points (its fmin tolerances are absolute, and mu and sigma are ~0.01):
    # polish it to the maximum of the likelihood, with the observed information for the standard errors
    fit = gev_fit(monthly.to_numpy())
    print(f"  GEV default fit log L {fit['loglik_default']:.4f}; maximum likelihood: xi {fit['xi']:.4f} (se {fit['se_xi']:.4f}), "
          f"mu {fit['mu']:.5f}, sigma {fit['sigma']:.5f}, log L {fit['loglik']:.4f} (higher by {fit['loglik'] - fit['loglik_default']:.2f}); "
          f"50-year monthly return level {stats.genextreme.ppf(1 - 1 / 600, -fit['xi'], fit['mu'], fit['sigma']):.4f}")
    # drawdown of the index
    level = pd.read_csv(D / "index.csv", parse_dates=["date"]).set_index("date")["level"]
    dd = level / level.cummax() - 1
    print("index max drawdown", dd.min())


def share_exceedances(q=0.95):
    prices = pd.read_csv(D / "prices.csv", parse_dates=["date"])
    losses = -prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
    out = {}
    for t in losses.columns:
        u = np.quantile(losses[t], q)
        out[t] = (losses[t][losses[t] > u] - u).to_numpy()
    return out


def pooled_fit(exc):
    """Common xi, one sigma per share: profile the likelihood over xi (each sigma maximised on its own)."""
    def profile(xi):
        total = 0.0
        for y in exc.values():
            r = optimize.minimize_scalar(lambda ls: gpd_negloglik([xi, np.exp(ls)], y), bounds=(np.log(1e-5), np.log(1.0)), method="bounded", options={"xatol": 1e-12})
            total += r.fun
        return total
    r = optimize.minimize_scalar(profile, bounds=(-0.5, 0.8), method="bounded", options={"xatol": 1e-10})
    return r.x, -r.fun


def bootstrap_50y(y, u, n, q, n_boot, rng):
    out = np.empty(n_boot)
    for b in range(n_boot):
        yb = y[rng.integers(0, len(y), len(y))]
        f = gpd_fit(yb)
        out[b] = pot_var(u, f["xi"], f["sigma"], n, len(y), q)
    return out


if __name__ == "__main__":
    exc = share_exceedances()
    sep = {t: gpd_fit(y) for t, y in exc.items()}
    xis = pd.Series({t: f["xi"] for t, f in sep.items()})
    ses = pd.Series({t: f["se_xi"] for t, f in sep.items()})
    ll_sep = sum(f["loglik"] for f in sep.values())
    xi_pool, ll_pool = pooled_fit(exc)
    lr = 2 * (ll_sep - ll_pool)
    print(f"60 shares: xi from {xis.min():.3f} ({xis.idxmin()}) to {xis.max():.3f} ({xis.idxmax()}), median {xis.median():.3f}, "
          f"median se {ses.median():.3f}; N_u per share {sorted(set(len(y) for y in exc.values()))}")
    print(f"pooled xi {xi_pool:.4f}, loglik pooled {ll_pool:.3f}, separate {ll_sep:.3f}, LR {lr:.3f}, df 59, p {stats.chi2.sf(lr, 59):.4f}")
    print("shares with |xi - pooled|/se > 1.96:", int((np.abs(xis - xi_pool) / ses > 1.96).sum()), "expected about", round(0.05 * 60, 1))
    print("shares with xi < 0:", int((xis < 0).sum()))
    x = index_losses(); n = len(x); u = np.quantile(x, 0.95); y = (x[x > u] - u).to_numpy()
    import time; t0 = time.time()
    boot = bootstrap_50y(y, u, n, Q50Y, 400, np.random.default_rng(20261201))
    print(f"bootstrap 400 fits {time.time() - t0:.1f}s; 90% interval {np.quantile(boot, 0.05):.4f} to {np.quantile(boot, 0.95):.4f}, median {np.median(boot):.4f}")


def drill_figures():
    """R.b5_8_rand_falls: the rand's once-a-decade daily fall against the dollar (scipy's fit, as the drill fixes it),
    and the shape's standard error from the observed information."""
    fx = pd.read_csv(D / "fx_rates.csv", parse_dates=["date"])
    z = (-fx[fx["currency"] == "ZAR"].set_index("date")["usd_per_unit"].pct_change().dropna()).to_numpy()
    u = np.quantile(z, 0.95)
    y = z[z > u] - u
    c, _, sigma = stats.genpareto.fit(y, floc=0)
    fit = gpd_fit(y)
    print(f"DRILL ZAR: N_u {len(y)}, scipy xi {c:.4f}, once a decade {pot_var(u, c, sigma, len(z), len(y), 1 - 1 / 2520):.4f}, "
          f"worst {z.max():.4f}; observed-information se of xi {fit['se_xi']:.3f} "
          f"(the expected-information approximation (1 + xi)/sqrt(N_u) would say {(1 + fit['xi']) / np.sqrt(len(y)):.3f})")


if __name__ == "__main__":
    drill_figures()
