"""B5.6 Kernel density estimation: every figure quoted in the lesson's prose, questions and debriefs.

Run with the sandbox interpreter: backend/sandbox/.venv/bin/python b5_6_figures.py
The client portfolio is the Okafor Family Trust's USD trust account (ACC0053): today's weights (market values in
holdings.csv) held constant and applied to each past day's simple returns, rebalanced daily, gross of fees.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import integrate, optimize, stats

D = Path(__file__).resolve().parents[3] / "v1" / "market"
prices = pd.read_csv(D / "prices.csv", parse_dates=["date"])
holdings = pd.read_csv(D / "holdings.csv")


def portfolio_returns(account="ACC0053"):
    book = holdings[holdings["account_id"] == account].set_index("ticker")["market_value"]
    w = book / book.sum()
    closes = prices.pivot(index="date", columns="ticker", values="close")[w.index]
    r = closes.pct_change().dropna()
    return r @ w, w


def silverman(x):
    x = np.asarray(x, float)
    iqr = np.subtract(*np.quantile(x, [0.75, 0.25]))
    return 0.9 * min(x.std(ddof=1), iqr / 1.34) * len(x) ** -0.2


def scott(x):
    return 1.06 * np.std(x, ddof=1) * len(x) ** -0.2


def kde(x, pts, h):
    z = (np.asarray(pts, float)[:, None] - np.asarray(x, float)[None, :]) / h
    return np.exp(-0.5 * z**2).sum(axis=1) / (len(x) * h * np.sqrt(2 * np.pi))


def kde_cdf(x, pts, h):
    return stats.norm.cdf((np.asarray(pts, float)[:, None] - np.asarray(x, float)[None, :]) / h).mean(axis=1)


def loo_loglik(x, h):
    x = np.asarray(x, float)
    n = len(x)
    z = (x[:, None] - x[None, :]) / h
    k = np.exp(-0.5 * z**2) / (h * np.sqrt(2 * np.pi))
    np.fill_diagonal(k, 0.0)
    return np.log(k.sum(axis=1) / (n - 1)).sum()


if __name__ == "__main__":
    rp, w = portfolio_returns()
    x = rp.to_numpy()
    n = len(x)
    print("holdings", w.round(4).to_dict())
    print(f"n {n}, mean {x.mean():.6f}, sd {x.std(ddof=1):.6f}, min {x.min():.4f} on {rp.idxmin().date()}, max {x.max():.4f}")
    print("excess kurtosis", stats.kurtosis(x), "skew", stats.skew(x))
    iqr = np.subtract(*np.quantile(x, [0.75, 0.25]))
    print(f"IQR {iqr:.6f}, IQR/1.34 {iqr/1.34:.6f}")
    hs, hsc = silverman(x), scott(x)
    print(f"silverman h {hs:.6f}  scott h {hsc:.6f} scipy scott {stats.gaussian_kde(x).factor * x.std(ddof=1):.6f}")
    # histogram stories: number of local maxima for several bin counts
    for bins in (10, 25, 60, 120):
        counts, edges = np.histogram(x, bins=bins)
        modes = sum(1 for i in range(1, bins - 1) if counts[i] > counts[i - 1] and counts[i] > counts[i + 1])
        width = edges[1] - edges[0]
        print(f"bins {bins}: width {width:.5f}, peaks {modes}, tallest bin centre {(edges[counts.argmax()] + width/2):.5f}")
    grid = np.linspace(x.min() - 0.02, x.max() + 0.02, 4001)
    for h in (hs / 4, hs, hs * 4):
        f = kde(x, grid, h)
        peaks = int(((f[1:-1] > f[:-2]) & (f[1:-1] > f[2:])).sum())
        print(f"h {h:.6f}: peaks {peaks}, integral {np.trapezoid(f, grid):.6f}")
    # LOO CV
    cand = np.linspace(0.0005, 0.006, 111)
    ll = np.array([loo_loglik(x, h) for h in cand])
    hcv = cand[ll.argmax()]
    res = optimize.minimize_scalar(lambda h: -loo_loglik(x, h), bounds=(0.0005, 0.006), method="bounded", options={"xatol": 1e-9})
    print(f"CV grid h {hcv:.6f}, continuous {res.x:.6f}, loglik {-res.fun:.3f}")
    for name, h in (("silverman", hs), ("scott", hsc), ("cv", res.x)):
        p2 = kde_cdf(x, [-0.02], h)[0]
        q01 = optimize.brentq(lambda v: kde_cdf(x, [v], h)[0] - 0.01, -0.2, 0.2, xtol=1e-12)
        q05 = optimize.brentq(lambda v: kde_cdf(x, [v], h)[0] - 0.05, -0.2, 0.2, xtol=1e-12)
        print(f"{name}: h {h:.6f} P(r<-2%) {p2:.4f}  1% q {q01:.5f}  5% q {q05:.5f}")
    print("empirical P(r<-2%)", (x < -0.02).mean(), "count", (x < -0.02).sum(), "1%", np.quantile(x, 0.01), "5%", np.quantile(x, 0.05))
    nrm = stats.norm(x.mean(), x.std(ddof=1))
    print("normal P(r<-2%)", nrm.cdf(-0.02), "1%", nrm.ppf(0.01))
    # beyond the data: P(r < worst day)
    worst = x.min()
    for name, h in (("silverman", hs),):
        print("P(r < worst)", kde_cdf(x, [worst], h)[0], "P(r < 1.5 worst)", kde_cdf(x, [1.5 * worst], h)[0], "t fit:", stats.t(*stats.t.fit(x)).cdf(1.5 * worst))
    # variance of a KDE (mixture)
    print("var sample (ddof=0)", x.var(), "kde var", x.var() + hs**2, "ratio sd", np.sqrt(1 + hs**2 / x.var()))


def apply_figures():
    """The Apply challenge's findings: the stated candidate grid, and the KDE's figures at the chosen bandwidth."""
    x = portfolio_returns()[0].to_numpy()
    candidates = np.linspace(0.0005, 0.006, 111)
    scores = np.array([loo_loglik(x, h) for h in candidates])
    h = candidates[scores.argmax()]
    p = kde_cdf(x, [-0.02], h)[0]
    q = optimize.brentq(lambda v: kde_cdf(x, [v], h)[0] - 0.01, -0.2, 0.2, xtol=1e-12)
    grid = np.linspace(x.min() - 0.02, x.max() + 0.02, 4001)
    f = kde(x, grid, h)
    peaks = int(((f[1:-1] > f[:-2]) & (f[1:-1] > f[2:])).sum())
    print(f"APPLY: cv h {h:.5f} (silverman {silverman(x):.5f}), CV at cv {scores.max():.3f}, at silverman-nearest "
          f"{loo_loglik(x, silverman(x)):.3f}; P(<-2%) {p:.4f}; 1% q {q:.5f}; peaks {peaks}; empirical {np.mean(x < -0.02):.5f}")
    return x, h


def master_figures(n_paths=8_000_000, seed=20261201):
    """The Master challenge: one-year outcomes from variance-matched KDE draws at the cross-validated bandwidth.
    Exact moments of the compounded outcome, and a large simulation for its quantiles (about 18 s). The checks'
    reference values come from 8,000,000 paths: 400,000 left the loss share two of its standard errors low."""
    x, h = apply_figures()
    m, v = x.mean(), x.var()
    print(f"MASTER: sd inflation of plain KDE draws {np.sqrt(1 + h**2 / v):.5f}")
    mean_outcome = (1 + m) ** 252 - 1
    var_outcome = ((1 + m) ** 2 + v) ** 252 - (1 + m) ** 504
    print(f"  exact mean outcome {mean_outcome:.6f}, sd {np.sqrt(var_outcome):.6f}")
    rng = np.random.default_rng(seed)
    scale = 1 / np.sqrt(1 + h**2 / v)
    out = np.empty(n_paths)
    for start in range(0, n_paths, 20_000):
        k = min(20_000, n_paths - start)
        draws = x[rng.integers(0, len(x), size=(k, 252))] + h * rng.standard_normal((k, 252))
        draws = m + (draws - m) * scale
        out[start:start + k] = np.prod(1 + draws, axis=1) - 1
    med, q05 = np.quantile(out, [0.5, 0.05])
    p10 = np.mean(out < -0.10)
    # density of the outcome at the two quantiles, for the standard errors of sample quantiles
    dens = stats.gaussian_kde(out)
    print(f"  simulated ({n_paths}): mean {out.mean():.6f}, median {med:.6f}, 5% {q05:.6f}, P(loss > 10%) {p10:.6f}, "
          f"density at median {dens(med)[0]:.4f}, at 5% {dens(q05)[0]:.4f}")
    return out


if __name__ == "__main__":
    master_figures()
