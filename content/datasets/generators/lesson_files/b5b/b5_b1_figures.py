"""B5.B1 The tail model: reference pipeline and every figure quoted in the briefing, parts and debriefs.

Run with the sandbox interpreter: backend/sandbox/.venv/bin/python b5_b1_figures.py
Portfolio: Ingrid's equity book of five sector sleeves (each the equal-weighted average of its sector's six daily
simple returns in their listing currencies), weights below, rebalanced daily, gross of costs.
"""
from pathlib import Path
import time

import numpy as np
import pandas as pd
from scipy import optimize, stats

D = Path(__file__).resolve().parents[3] / "v1"
SLEEVES = ("Financials", "Technology", "Energy", "Real Estate", "Utilities")
WEIGHTS = np.array([0.25, 0.25, 0.20, 0.15, 0.15])
TAIL_Q = 0.10          # the lower 10% of each sleeve's returns is modelled by a GPD


def sleeve_returns(prices):
    sec = pd.read_csv(D / "market" / "securities.csv").set_index("ticker")["sector"]
    r = prices.pivot(index="date", columns="ticker", values="close").sort_index().pct_change().dropna()
    return pd.DataFrame({s: r[sec.index[sec == s]].mean(axis=1) for s in SLEEVES})


def nll(xi, sigma, y):
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def fit_tail(x, q=TAIL_Q):
    losses = -np.asarray(x, float)
    u = np.quantile(losses, 1 - q)
    y = losses[losses > u] - u
    c, _, sc = stats.genpareto.fit(y, floc=0)
    r = optimize.minimize(lambda p: nll(p[0], p[1], y), [c, sc], method="Nelder-Mead", options={"xatol": 1e-12, "fatol": 1e-12, "maxiter": 20000})
    xi, sigma = r.x
    ll_gpd = -r.fun
    ll_exp = -(len(y) * np.log(y.mean()) + len(y))
    return dict(threshold=u, xi=xi, sigma=sigma, n_exceed=len(y), n=len(losses), loglik=ll_gpd, loglik_exp=ll_exp, data=np.sort(np.asarray(x, float)))


def marginal_quantile(fit, u):
    u = np.asarray(u, float)
    p_tail = fit["n_exceed"] / fit["n"]
    out = np.quantile(fit["data"], np.clip(u, 0, 1))
    tail = u < p_tail
    xi, s, thr = fit["xi"], fit["sigma"], fit["threshold"]
    loss = thr + s / xi * ((u[tail] / p_tail) ** (-xi) - 1)
    out[tail] = -loss
    return out


def kendall_corr(x):
    d = x.shape[1]
    R = np.eye(d)
    for i in range(d):
        for j in range(i + 1, d):
            R[i, j] = R[j, i] = np.sin(np.pi / 2 * stats.kendalltau(x[:, i], x[:, j])[0])
    w, V = np.linalg.eigh(R)
    if w.min() < 1e-8:
        B = V @ np.diag(np.maximum(w, 1e-8)) @ V.T
        dd = np.sqrt(np.diag(B)); R = B / np.outer(dd, dd)
    return R


def t_loglik(u, R, nu):
    x = stats.t.ppf(u, nu)
    return float(np.sum(stats.multivariate_t(loc=np.zeros(u.shape[1]), shape=R, df=nu).logpdf(x) - stats.t.logpdf(x, nu).sum(axis=1)))


def fit_dependence(x):
    x = np.asarray(x, float)
    u = np.column_stack([stats.rankdata(x[:, j]) for j in range(x.shape[1])]) / (len(x) + 1)
    R = kendall_corr(x)
    r = optimize.minimize_scalar(lambda ln: -t_loglik(u, R, np.exp(ln)), bounds=(np.log(2), np.log(200)), method="bounded", options={"xatol": 1e-9})
    return R, float(np.exp(r.x))


def simulate(fits, R, nu, n, rng):
    L = np.linalg.cholesky(R)
    z = rng.standard_normal((n, len(fits))) @ L.T
    w = rng.chisquare(nu, size=(n, 1))
    u = stats.t.cdf(z / np.sqrt(w / nu), nu)
    return np.column_stack([marginal_quantile(f, u[:, j]) for j, f in enumerate(fits)])


def var_es(port, level=0.99):
    q = np.quantile(port, 1 - level)
    return -q, -port[port <= q].mean()


def kupiec(losses, var, level=0.99):
    n = len(losses); x = int((losses > var).sum()); p = 1 - level
    phat = x / n
    ll0 = (n - x) * np.log(1 - p) + x * np.log(p)
    ll1 = (n - x) * np.log(1 - phat) + (x * np.log(phat) if x > 0 else 0.0)
    lr = -2 * (ll0 - ll1)
    return x, n * p, lr, stats.chi2.sf(lr, 1)


if __name__ == "__main__":
    prices = pd.read_csv(D / "market" / "prices.csv", parse_dates=["date"])
    s = sleeve_returns(prices)
    x = s.to_numpy()
    port_hist = x @ WEIGHTS
    print("days", len(s), "portfolio hist VaR99/ES99", var_es(port_hist), "sd", port_hist.std(ddof=1))
    fits = [fit_tail(x[:, j]) for j in range(5)]
    for name, f in zip(SLEEVES, fits):
        lr = 2 * (f["loglik"] - f["loglik_exp"])
        print(f"  {name}: u {f['threshold']:.5f} N {f['n_exceed']} xi {f['xi']:.4f} sigma {f['sigma']:.5f} LR vs exp {lr:.3f} p {stats.chi2.sf(lr, 1):.4f}")
    t0 = time.time(); R, nu = fit_dependence(x); print(f"nu {nu:.4f} ({time.time() - t0:.2f}s)\n", np.round(R, 3), "min eig", np.linalg.eigvalsh(R).min())
    t0 = time.time()
    sim = simulate(fits, R, nu, 200_000, np.random.default_rng(20261201))
    port = sim @ WEIGHTS
    v, e = var_es(port)
    print(f"model VaR99 {v:.5f} ES99 {e:.5f} ({time.time() - t0:.2f}s); 99.9% {var_es(port, 0.999)}")
    big = simulate(fits, R, nu, 2_000_000, np.random.default_rng(20261299)) @ WEIGHTS
    vb, eb = var_es(big)
    dens = stats.gaussian_kde(big[::50])(-vb)[0]
    tail = big[big <= -vb]
    print(f"2M: VaR99 {vb:.6f} density {dens:.4f} ES99 {eb:.6f} tail sd {tail.std():.6f}")
    for lvl in (0.04, 0.05):
        p = np.mean(big <= -lvl); print(f"P(loss > {lvl}) {p:.6f}")
    # Gaussian copula with the same marginals
    Lg = np.linalg.cholesky(R)
    zg = np.random.default_rng(20261201).standard_normal((200_000, 5)) @ Lg.T
    simg = np.column_stack([marginal_quantile(f, stats.norm.cdf(zg[:, j])) for j, f in enumerate(fits)]) @ WEIGHTS
    print("gaussian copula VaR99/ES99", var_es(simg))
    # Validation on environments
    for env in ("bear", "high_volatility", "calm_bull"):
        ep = pd.read_parquet(D / "environments" / f"{env}_prices.parquet")
        er = sleeve_returns(ep).to_numpy() @ WEIGHTS
        for name, vv in (("t+gpd", v), ("gauss", var_es(simg)[0]), ("hist", var_es(port_hist)[0])):
            k = kupiec(-er, vv)
            print(f"  {env} {name}: breaches {k[0]} expected {k[1]:.2f} LR {k[2]:.3f} p {k[3]:.4g}")
        print(f"  {env}: env hist VaR99 {var_es(er)[0]:.4f}, worst {er.min():.4f}")


def importance_sampled(fits, R, nu, loss, n, rng, c=1.75):
    """P(book loss > loss) by importance sampling: the independent normals shifted by -c along L'w (B5.2)."""
    L = np.linalg.cholesky(R)
    a = L.T @ WEIGHTS
    delta = -c * a / np.linalg.norm(a)
    e = rng.standard_normal((n, len(fits))) + delta
    weight = np.exp(-e @ delta + delta @ delta / 2)
    w = rng.chisquare(nu, size=(n, 1))
    u = stats.t.cdf((e @ L.T) / np.sqrt(w / nu), nu)
    book = np.column_stack([marginal_quantile(f, u[:, j]) for j, f in enumerate(fits)]) @ WEIGHTS
    y = (book <= -loss) * weight
    return y.mean(), y.std(ddof=1) / np.sqrt(n)


def part2_truths():
    prices = pd.read_csv(D / "market" / "prices.csv", parse_dates=["date"])
    x = sleeve_returns(prices).to_numpy()
    fits = [fit_tail(x[:, j]) for j in range(5)]
    R, nu = fit_dependence(x)
    for loss in (0.05, 0.04):
        est = [importance_sampled(fits, R, nu, loss, 400_000, np.random.default_rng(seed)) for seed in range(30)]
        m = np.array([e[0] for e in est]); se = np.array([e[1] for e in est])
        print(f"P(loss > {loss}): IS mean {m.mean():.7f} (se of mean {m.std(ddof=1) / np.sqrt(len(m)):.2e}); per-run se {se.mean():.2e}, sd {m.std(ddof=1):.2e}")
    vs, es = [], []
    for seed in range(40):
        book = simulate(fits, R, nu, 200_000, np.random.default_rng(1000 + seed)) @ WEIGHTS
        v, e = var_es(book); vs.append(v); es.append(e)
    print(f"200k: VaR mean {np.mean(vs):.6f} sd {np.std(vs, ddof=1):.2e}; ES mean {np.mean(es):.6f} sd {np.std(es, ddof=1):.2e}")
    Lg = np.linalg.cholesky(R)
    gv = []
    for seed in range(20):
        zg = np.random.default_rng(3000 + seed).standard_normal((200_000, 5)) @ Lg.T
        gv.append(var_es(np.column_stack([marginal_quantile(f, stats.norm.cdf(zg[:, j])) for j, f in enumerate(fits)]) @ WEIGHTS)[0])
    print(f"gaussian 200k VaR mean {np.mean(gv):.6f} sd {np.std(gv, ddof=1):.2e}")


if __name__ == "__main__":
    part2_truths()


def part2_spread(runs=100):
    """Mean and spread of the book's simulated 99% VaR and ES at 200,000 draws over many seeds, as the Part 2 and
    Part 3 checks use them (VaR mean 0.024403, sd 1.45e-4; ES mean 0.032904, sd 3.56e-4 when last run)."""
    prices = pd.read_csv(D / "market" / "prices.csv", parse_dates=["date"])
    x = sleeve_returns(prices).to_numpy()
    fits = [fit_tail(x[:, j]) for j in range(5)]
    R, nu = fit_dependence(x)
    v, e = [], []
    for seed in range(runs):
        book = simulate(fits, R, nu, 200_000, np.random.default_rng(30_000 + seed)) @ WEIGHTS
        a, b = var_es(book)
        v.append(a); e.append(b)
    print(f"VaR mean {np.mean(v):.6f} sd {np.std(v, ddof=1):.3e} | ES mean {np.mean(e):.6f} sd {np.std(e, ddof=1):.3e}")


_MODEL = {}


def _reference_run(task):
    kind, seed, loss = task
    fits, R, nu = _MODEL["fits"], _MODEL["R"], _MODEL["nu"]
    rng = np.random.default_rng(seed)
    if kind == "t":
        return var_es(simulate(fits, R, nu, 200_000, rng) @ WEIGHTS)
    if kind == "gaussian":
        z = rng.standard_normal((200_000, 5)) @ np.linalg.cholesky(R).T
        return var_es(np.column_stack([marginal_quantile(f, stats.norm.cdf(z[:, j])) for j, f in enumerate(fits)]) @ WEIGHTS)
    return importance_sampled(fits, R, nu, loss, 200_000, rng)


def check_references(processes=8):
    """The reference values in the Part 2 and Part 3 checks (slow: about 1,000 s of processor time, run in parallel).
    VaR and ES of the t-copula book at 200,000 draws over 400 seeds; the Gaussian copula's VaR over 320 seeds; the
    importance-sampled stress probabilities from 1,600 runs of 200,000 draws at a 5% loss and 1,100 at 4% (the
    estimates have heavy-tailed weights, so fewer runs left them biased by several of their standard errors)."""
    import multiprocessing as mp

    prices = pd.read_csv(D / "market" / "prices.csv", parse_dates=["date"])
    x = sleeve_returns(prices).to_numpy()
    _MODEL["fits"] = [fit_tail(x[:, j]) for j in range(5)]
    _MODEL["R"], _MODEL["nu"] = fit_dependence(x)
    tasks = ([("t", 40_000 + s, None) for s in range(400)] + [("gaussian", 50_000 + s, None) for s in range(320)]
             + [("is", 60_000 + s, 0.05) for s in range(1600)] + [("is", 70_000 + s, 0.04) for s in range(1100)])
    with mp.get_context("fork").Pool(processes) as pool:
        out = pool.map(_reference_run, tasks, chunksize=10)
    t = np.array(out[:400]); g = np.array(out[400:720]); p5 = np.array(out[720:2320]); p4 = np.array(out[2320:])
    print(f"VAR_200K, VAR_SD = {t[:, 0].mean():.6f}, {t[:, 0].std(ddof=1):.3g}")
    print(f"ES_200K, ES_SD = {t[:, 1].mean():.6f}, {t[:, 1].std(ddof=1):.3g}")
    print(f"GAUSS_VAR_200K, GAUSS_VAR_SD = {g[:, 0].mean():.6f}, {g[:, 0].std(ddof=1):.3g}")
    for name, a in (("P5", p5), ("P4", p4)):
        print(f"{name}, {name}_SE = {a[:, 0].mean():.7f}, {a[:, 0].std(ddof=1) / np.sqrt(len(a)):.2g}")


if __name__ == "__main__" and "references" in __import__("sys").argv:
    check_references()
