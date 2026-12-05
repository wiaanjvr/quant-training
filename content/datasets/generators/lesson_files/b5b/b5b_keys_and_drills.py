"""B5.6 to B5.B1: question keys, review-drill figures and check constants not produced by the per-lesson scripts.

Run with the sandbox interpreter from this folder: ../../../../../backend/sandbox/.venv/bin/python b5b_keys_and_drills.py
(the importance-sampling and nu-spread sections take a minute or two).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

V1 = Path(__file__).resolve().parents[3] / "v1"


def section(title):
    print(f"\n== {title}")


def silverman(x):
    iqr = np.quantile(x, 0.75) - np.quantile(x, 0.25)
    return 0.9 * min(np.std(x, ddof=1), iqr / 1.34) * len(x) ** -0.2


def huber(x, k=1.345):
    s = 1.4826 * np.median(np.abs(x - np.median(x)))
    mu = np.median(x)
    for _ in range(1000):
        w = np.minimum(1.0, k * s / np.maximum(np.abs(x - mu), 1e-300))
        mu = np.sum(w * x) / np.sum(w)
    return mu


fx = pd.read_csv(V1 / "market" / "fx_rates.csv", parse_dates=["date"])
moves = fx.pivot(index="date", columns="currency", values="usd_per_unit").pct_change().dropna()

section("B5.6 keys and drill")
print("q1 Silverman, n 1000, sd 0.01, IQR 0.012:", 0.9 * min(0.01, 0.012 / 1.34) * 1000**-0.2)
print("q5 KDE sd, sd 0.01 on n, h 0.003:", np.sqrt(0.01**2 + 0.003**2))
g = moves["GBP"].to_numpy()
h = silverman(g)
print(f"drill GBP: n {len(g)}, bandwidth {h:.6f}, KDE P(< -1%) {stats.norm.cdf((-0.01 - g) / h).mean():.4f}, "
      f"days below -1% {(g < -0.01).sum()} ({np.mean(g < -0.01):.4f})")

section("B5.7 keys and drill")
print("q3 Huber weight at 10 scale units:", min(1, 1.345 / 10))
S = np.array([[0.04, 0.012], [0.012, 0.01]])
m = np.trace(S) / 2
shrunk = 0.25 * m * np.eye(2) + 0.75 * S
print("q4 shrunk covariance", shrunk[0, 1], "variances", np.diag(shrunk), "correlation", shrunk[0, 1] / np.sqrt(np.prod(np.diag(shrunk))),
      "before", S[0, 1] / np.sqrt(np.prod(np.diag(S))))
fees = np.array([12.40, 11.95, 13.10, 12.75, 1240.00, 12.20, 11.80, 12.95, 13.40, 12.10,
                 12.60, 125.50, 12.85, 12.30, 11.70, 13.05, 12.45, 12.90, 12.15, 12.55])
print(f"drill fees: mean {fees.mean():.3f}, median {np.median(fees):.3f}, Huber {huber(fees):.4f}")

section("B5.8 keys and drill")
print("q1 GEV c -0.25 -> xi 0.25: moments of order below", 1 / 0.25, "-> three whole-number moments")
print("q3 VaR:", 0.02 + 0.006 / 0.2 * ((1000 / 50 * 0.001) ** -0.2 - 1))
z = -moves["ZAR"].to_numpy()
u = np.quantile(z, 0.95)
y = z[z > u] - u
c, _, sc = stats.genpareto.fit(y, floc=0)
q = 1 - 1 / (10 * 252)
print(f"drill ZAR: threshold {u:.5f}, N {len(y)}, xi {c:.4f}, sigma {sc:.6f}, once a decade {u + sc / c * ((len(z) / len(y) * (1 - q)) ** -c - 1):.4f}, worst {z.max():.4f}")

section("B5.9 keys, the shared-divisor bug, and drill")
print("q1 sin(pi/4):", np.sin(np.pi / 4), " q4 lambda(0.5, 4):", 2 * stats.t.cdf(-np.sqrt(5 * 0.5 / 1.5), 5))
rng = np.random.default_rng(20261201)
L = np.linalg.cholesky([[1, 0.3725], [0.3725, 1]])
zz = rng.standard_normal((400_000, 2)) @ L.T
shared = np.mean(np.all(stats.t.cdf(zz / np.sqrt(rng.chisquare(4.1, (400_000, 1)) / 4.1), 4.1) <= 0.01, axis=1))
separate = np.mean(np.all(stats.t.cdf(zz / np.sqrt(rng.chisquare(4.1, (400_000, 2)) / 4.1), 4.1) <= 0.01, axis=1))
print(f"joint 1% share: shared divisor {shared:.5f}, separate divisors {separate:.5f}, factor {shared / separate:.1f}")
tau = stats.kendalltau(moves["GBP"], moves["EUR"])[0]
rho = np.sin(np.pi * tau / 2)
print(f"drill GBP/EUR: tau {tau:.4f}, rho {rho:.4f}, lambda at nu 5 {2 * stats.t.cdf(-np.sqrt(6 * (1 - rho) / (1 + rho)), 6):.4f}")

section("B5.10 keys, explore e4 and drill")
t = np.array([2, 3, 3, 5, 8]); e = np.array([1, 1, 0, 1, 0])
print("q2 Greenwood SE at S = 0.8, n 5, d 1:", np.sqrt(0.64 * 1 / (5 * 4)), " q6 exp(1.57):", np.exp(1.57))
from b5_10_figures import END, LANDMARK, cox, landmark_cohort
cohort = landmark_cohort()
years, out = cohort["years"], cohort["delisted"]
cd = lambda mask: stats.CensoredData(uncensored=years[mask & out].to_numpy(), right=years[mask & ~out].to_numpy())
tech, util = cohort["sector"] == "Technology", cohort["sector"] == "Utilities"
print(f"explore e4: Technology {out[tech].sum()} of {tech.sum()}, Utilities {out[util].sum()} of {util.sum()}, "
      f"log-rank p {stats.logrank(cd(tech), cd(util)).pvalue:.4f}")
ok = cohort["price_change"].notna()
b1, se1, ll1 = cox(years[ok].to_numpy(), out[ok].to_numpy(), cohort["loss"][ok].astype(float).to_numpy())
X = np.column_stack([cohort["loss"][ok].astype(float), np.log1p(cohort["price_change"][ok])])
b2, se2, ll2 = cox(years[ok].to_numpy(), out[ok].to_numpy(), X)
print(f"Cox on {ok.sum()} companies ({out[ok].sum()} delistings): loss alone HR {np.exp(b1[0]):.3f}; with price: loss HR "
      f"{np.exp(b2[0]):.3f}, price coef {b2[1]:.4f} (se {se2[1]:.4f}), halving HR {np.exp(b2[1] * np.log(0.5)):.3f}, LR {2 * (ll2 - ll1):.3f}")
years_f = np.array([1.5, 2.0, 2.0, 3.5, 4.0, 4.5, 5.0, 6.0, 6.5, 7.0, 8.0, 8.5, 9.0, 10.0, 11.0, 12.0])
closed = np.array([1, 0, 1, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0, 1, 0], bool)
res = stats.ecdf(stats.CensoredData(uncensored=years_f[closed], right=years_f[~closed]))
print("drill funds: KM median", res.sf.quantiles[res.sf.probabilities <= 0.5][0], "median age of the closed", np.median(years_f[closed]))

section("B5.B1 drill and the importance-sampling shift")
level = pd.read_csv(V1 / "market" / "index.csv", parse_dates=["date"]).set_index("date")["level"]
r = level.pct_change().dropna()
var = -(r.iloc[:261].mean() + r.iloc[:261].std(ddof=1) * stats.norm.ppf(0.01))
losses = -r.iloc[261:].to_numpy()
n, x = len(losses), int((losses > var).sum())
lr = -2 * ((n - x) * np.log(0.99) + x * np.log(0.01) - (n - x) * np.log(1 - x / n) - x * np.log(x / n))
print(f"drill Kupiec: VaR {var:.4f}, {x} breaches of {n} days, expected {n * 0.01:.2f}, LR {lr:.3f}, p {stats.chi2.sf(lr, 1):.4f}")
from b5_b1_figures import D, WEIGHTS, fit_dependence, fit_tail, marginal_quantile, sleeve_returns
xs = sleeve_returns(pd.read_csv(D / "market" / "prices.csv", parse_dates=["date"])).to_numpy()
fits = [fit_tail(xs[:, j]) for j in range(5)]
R, nu = fit_dependence(xs)
Lc = np.linalg.cholesky(R)
a = Lc.T @ WEIGHTS
for shift in (0.0, 1.5, 2.0, 3.0):
    ests = []
    for rep in range(5):
        g = np.random.default_rng(100 + rep)
        delta = -shift * a / np.linalg.norm(a)
        ee = g.standard_normal((200_000, 5)) + delta
        weight = np.exp(-ee @ delta + delta @ delta / 2)
        uu = stats.t.cdf((ee @ Lc.T) / np.sqrt(g.chisquare(nu, (200_000, 1)) / nu), nu)
        book = np.column_stack([marginal_quantile(f, uu[:, j]) for j, f in enumerate(fits)]) @ WEIGHTS
        vals = (book <= -0.05) * weight
        ests.append(vals.std(ddof=1) / np.sqrt(200_000))
    print(f"IS shift {shift}: reported se {np.mean(ests):.2e}, variance ratio against plain {(0.000584 * 0.999416 / 200_000) / np.mean(ests) ** 2:.1f}")

section("B5.9 apply: spread of the fitted nu for 3,000 draws of a t(5) copula, correlation 0.4 (150 samples)")
from b5_9_figures import kendall_corr, t_copula_loglik


def fit_nu(sample):
    uu = np.column_stack([stats.rankdata(sample[:, j]) for j in range(2)]) / (len(sample) + 1)
    Rr = kendall_corr(pd.DataFrame(sample))
    best = optimize.minimize_scalar(lambda ln: -t_copula_loglik(uu, Rr, np.exp(ln)), bounds=(np.log(2), np.log(200)),
                                    method="bounded", options={"xatol": 1e-9})
    return np.exp(best.x)


nus = []
for seed in range(150):
    g = np.random.default_rng(7000 + seed)
    zz = g.standard_normal((3000, 2)) @ np.linalg.cholesky([[1, 0.4], [0.4, 1]]).T
    nus.append(fit_nu(zz / np.sqrt(g.chisquare(5.0, (3000, 1)) / 5.0)))
print(f"nu mean {np.mean(nus):.3f}, sd {np.std(nus, ddof=1):.3f}")
