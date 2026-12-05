"""B5.9 Copulas: every figure quoted in the lesson's prose, questions and debriefs.

Run with the sandbox interpreter: backend/sandbox/.venv/bin/python b5_9_figures.py
Sleeves are equal-weighted baskets of a sector's six shares: the average of their daily simple returns in their
listing currencies (currency effects left out). Pseudo-observations are ranks / (n + 1).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, special, stats

D = Path(__file__).resolve().parents[3] / "v1"


def sleeves(prices_path=D / "market" / "prices.csv", sectors=("Financials", "Real Estate")):
    sec = pd.read_csv(D / "market" / "securities.csv").set_index("ticker")["sector"]
    if str(prices_path).endswith(".parquet"):
        prices = pd.read_parquet(prices_path)
    else:
        prices = pd.read_csv(prices_path, parse_dates=["date"])
    r = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
    return pd.DataFrame({s: r[sec.index[sec == s]].mean(axis=1) for s in sectors})


def pseudo(df):
    return df.rank().to_numpy() / (len(df) + 1)


def t_copula_loglik(u, corr, nu):
    x = stats.t.ppf(u, nu)
    d = u.shape[1]
    inv = np.linalg.inv(corr)
    logdet = np.linalg.slogdet(corr)[1]
    q = np.einsum("ij,jk,ik->i", x, inv, x)
    joint = (special.gammaln((nu + d) / 2) - special.gammaln(nu / 2) - d / 2 * np.log(nu * np.pi) - 0.5 * logdet
             - (nu + d) / 2 * np.log1p(q / nu))
    return float(np.sum(joint - stats.t.logpdf(x, nu).sum(axis=1)))


def gauss_copula_loglik(u, corr):
    z = stats.norm.ppf(u)
    inv = np.linalg.inv(corr)
    q = np.einsum("ij,jk,ik->i", z, inv, z)
    return float(np.sum(-0.5 * np.linalg.slogdet(corr)[1] - 0.5 * (q - (z**2).sum(axis=1))))


def kendall_corr(df):
    d = df.shape[1]
    R = np.eye(d)
    for i in range(d):
        for j in range(i + 1, d):
            R[i, j] = R[j, i] = np.sin(np.pi / 2 * stats.kendalltau(df.iloc[:, i], df.iloc[:, j])[0])
    return R


def fit_nu(u, corr):
    r = optimize.minimize_scalar(lambda ln: -t_copula_loglik(u, corr, np.exp(ln)), bounds=(np.log(1.5), np.log(200)),
                                 method="bounded", options={"xatol": 1e-10})
    return float(np.exp(r.x)), -r.fun


def joint_lower(u, q):
    return float(np.mean(np.all(u <= q, axis=1)))


def gauss_joint(rho, q):
    z = stats.norm.ppf(q)
    return float(stats.multivariate_normal([0, 0], [[1, rho], [rho, 1]]).cdf([z, z]))


def t_joint(rho, nu, q):
    """P(U1 <= q, U2 <= q) for a bivariate t copula, by one-dimensional integration over the shared chi-square."""
    from scipy import integrate
    x = stats.t.ppf(q, nu)

    def integrand(w):
        s = np.sqrt(w / nu)
        return stats.multivariate_normal([0, 0], [[1, rho], [rho, 1]]).cdf([x * s, x * s]) * stats.chi2.pdf(w, nu)
    return float(integrate.quad(integrand, 0, np.inf, limit=200, epsabs=1e-12)[0])


def t_lambda(rho, nu):
    return float(2 * stats.t.cdf(-np.sqrt((nu + 1) * (1 - rho) / (1 + rho)), nu + 1))


if __name__ == "__main__":
    s = sleeves()
    u = pseudo(s)
    n = len(s)
    pear = s.corr().iloc[0, 1]
    tau = stats.kendalltau(s.iloc[:, 0], s.iloc[:, 1])[0]
    rho = np.sin(np.pi * tau / 2)
    spear = stats.spearmanr(s.iloc[:, 0], s.iloc[:, 1])[0]
    print(f"n {n}; pearson {pear:.4f}; kendall tau {tau:.4f} -> rho {rho:.4f}; spearman {spear:.4f} -> 2 sin(pi rs/6) {2*np.sin(np.pi*spear/6):.4f}")
    R = np.array([[1, rho], [rho, 1]])
    nu, llt = fit_nu(u, R)
    llg = gauss_copula_loglik(u, R)
    print(f"nu hat {nu:.3f}; loglik t {llt:.3f} gaussian {llg:.3f}; LR {2*(llt-llg):.3f}; AIC t {2*1-2*llt:.2f}? (rho counted in both)")
    for q in (0.05, 0.01):
        emp = joint_lower(u, q)
        print(f"q {q}: empirical joint {emp:.5f} ({int(round(emp*n))} days), cond {emp/q:.4f}; gauss joint {gauss_joint(rho, q):.5f} cond {gauss_joint(rho, q)/q:.4f}; "
              f"t joint {t_joint(rho, nu, q):.5f} cond {t_joint(rho, nu, q)/q:.4f}; independent {q*q:.5f}")
    print(f"t tail dependence lambda {t_lambda(rho, nu):.4f}; gaussian 0")
    # calm vs crisis correlation
    regimes = pd.read_csv(D / "market" / "regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
    reg = regimes.reindex(s.index)
    for g in ("calm", "bull", "bear", "high_volatility"):
        sub = s[reg == g]
        print(f"  {g}: days {len(sub)} pearson {sub.corr().iloc[0,1]:.3f}")
    # worst days
    both_bad = (u[:, 0] <= 0.05) & (u[:, 1] <= 0.05)
    print("joint 5% days by regime", reg[both_bad].value_counts().to_dict())


CYCLICAL = ("Financials", "Real Estate", "Industrials", "Consumer Discretionary")


def sim_copula(R, nu, n, rng):
    L = np.linalg.cholesky(R)
    z = rng.standard_normal((n, R.shape[0])) @ L.T
    if nu is None:
        return stats.norm.cdf(z)
    w = rng.chisquare(nu, size=(n, 1))
    return stats.t.cdf(z / np.sqrt(w / nu), nu)


def portfolio_sim(df, weights, nu, n, rng):
    R = kendall_corr(df)
    u = sim_copula(R, nu, n, rng)
    x = np.column_stack([np.quantile(df.iloc[:, j].to_numpy(), u[:, j]) for j in range(df.shape[1])])
    return x @ weights, u


if __name__ == "__main__":
    s4 = sleeves(sectors=CYCLICAL)
    u4 = pseudo(s4)
    R4 = kendall_corr(s4)
    print("4 sleeves Kendall corr\n", np.round(R4, 3), "eig min", np.linalg.eigvalsh(R4).min())
    nu4, ll4 = fit_nu(u4, R4)
    llg4 = gauss_copula_loglik(u4, R4)
    print(f"nu4 {nu4:.3f} loglik t {ll4:.3f} gauss {llg4:.3f}")
    emp = int(np.all(u4 <= 0.05, axis=1).sum())
    w = np.full(4, 0.25)
    hist = s4.to_numpy() @ w
    print("all four in worst 5%: observed days", emp, "share", emp / len(s4))
    for name, nu in (("gauss", None), ("t", nu4)):
        rng = np.random.default_rng(20261201)
        port, u = portfolio_sim(s4, w, nu, 1_000_000, rng)
        p = np.mean(np.all(u <= 0.05, axis=1))
        var99 = -np.quantile(port, 0.01)
        es99 = -port[port <= np.quantile(port, 0.01)].mean()
        dens = stats.gaussian_kde(port[::20])(np.quantile(port, 0.01))[0]
        print(f"{name}: P(all four <= 5%) {p:.6f} -> days {p*len(s4):.2f}; VaR99 {var99:.5f} ES99 {es99:.5f} density at q01 {dens:.3f}")
    print("historical VaR99", -np.quantile(hist, 0.01), "ES99", -hist[hist <= np.quantile(hist, 0.01)].mean())


def master_truths(n=1_000_000, seed=20261202):
    """Reference values (independent seed) for the Master's sampled findings, with each one's spread."""
    s4 = sleeves(sectors=CYCLICAL)
    u4 = pseudo(s4)
    R4 = kendall_corr(s4)
    r = optimize.minimize_scalar(lambda ln: -t_copula_loglik(u4, R4, np.exp(ln)), bounds=(np.log(2), np.log(200)),
                                 method="bounded", options={"xatol": 1e-10})
    nu4 = float(np.exp(r.x))
    w = np.full(4, 0.25)
    print(f"MASTER nu {nu4:.6f}")
    for name, nu in (("gauss", None), ("t", nu4)):
        port, u = portfolio_sim(s4, w, nu, n, np.random.default_rng(seed))
        p = np.mean(np.all(u <= 0.05, axis=1))
        p1 = np.mean(np.all(u <= 0.01, axis=1))
        q = np.quantile(port, 0.01)
        tail = port[port <= q]
        dens = stats.gaussian_kde(port[::20])(q)[0]
        print(f"  {name}: p5 {p:.6f} p1 {p1:.7f} VaR99 {-q:.6f} density {dens:.4f} ES99 {-tail.mean():.6f} tail sd {tail.std():.6f}")


if __name__ == "__main__":
    master_truths()


def _pooled_chunk(args):
    nu, seed, n = args
    s4 = sleeves(sectors=CYCLICAL)
    port, u = portfolio_sim(s4, np.full(4, 0.25), nu, n, np.random.default_rng(seed))
    q = np.quantile(port, 0.01)
    return np.mean(np.all(u <= 0.05, axis=1)), np.mean(np.all(u <= 0.01, axis=1)), -q, -port[port <= q].mean()


def master_truths_pooled(chunks=320, n=1_000_000):
    """Pooled reference over 320 million days per copula (320 seeds of a million days, as a player runs it), for the
    Master's sampled checks: the means are the truths, and the spread across chunks is each figure's standard
    deviation for one simulation of a million days. (Review: 12 chunks gave spreads off by up to 20% and joint-tail
    probabilities 1 to 2 standard errors high; a 200-million-day check of the orthant probabilities agrees with these.)"""
    from multiprocessing import Pool
    s4 = sleeves(sectors=CYCLICAL)
    u4 = pseudo(s4)
    R4 = kendall_corr(s4)
    r = optimize.minimize_scalar(lambda ln: -t_copula_loglik(u4, R4, np.exp(ln)), bounds=(np.log(2), np.log(200)),
                                 method="bounded", options={"xatol": 1e-10})
    nu4 = float(np.exp(r.x))
    for name, nu, base in (("gauss", None, 40_000), ("t", nu4, 60_000)):
        with Pool() as pool:
            out = np.array(pool.map(_pooled_chunk, [(nu, base + k, n) for k in range(chunks)]))
        mean, sd = out.mean(axis=0), out.std(axis=0, ddof=1)
        print(f"POOLED {name} ({chunks} x {n}): p5 {mean[0]:.7f} p1 {mean[1]:.7f} VaR {mean[2]:.6f} (sd per 1M {sd[2]:.2e}) "
              f"ES {mean[3]:.6f} (sd per 1M {sd[3]:.2e}); days at 5% {782 * mean[0]:.3f}")


if __name__ == "__main__":
    master_truths_pooled()
