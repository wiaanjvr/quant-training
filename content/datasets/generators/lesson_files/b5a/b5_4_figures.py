"""B5.4 Bayesian inference (and B5.5's references): the review table, and every figure quoted in the prose.

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/b5a/b5_4_figures.py [--write]

review_table.csv is B4.B1's method applied to its buy list (content/lessons/B4/B4.B1/part1/files): for each of the
twenty managers, the OLS intercept of monthly fund returns on benchmark returns times 12 (`alpha`, net of fees, as the
returns are NAV returns) and its Newey-West standard error with 3 lags, Bartlett weights, no small-sample factor, times
12 (`alpha_se`), with the number of months. --write saves it to the B5.4 and B5.5 challenge folders that use it.

The hierarchical model: alpha_hat_j ~ N(a_j, s_j^2), a_j ~ N(mu, tau^2). Empirical Bayes maximises the marginal
likelihood, alpha_hat_j ~ N(mu, s_j^2 + tau^2). Full Bayes puts a flat prior on mu and a half-normal prior with scale S
on tau, and integrates on the grid tau = 0, 0.0005, ..., 0.08.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

ROOT = Path(__file__).resolve().parents[5]
SRC = ROOT / "content/lessons/B4/B4.B1/part1/files"
buy = pd.read_csv(SRC / "buy_list.csv")


def newey_west(y, x, lags=3):
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for lag in range(1, lags + 1):
        G = Xe[lag:].T @ Xe[:-lag]
        S += (1 - lag / (lags + 1)) * (G + G.T)
    inv = np.linalg.inv(X.T @ X)
    return 12 * b[0], 12 * math.sqrt((inv @ S @ inv)[0, 0]), n


rows = []
for name, g in buy.groupby("manager"):
    a, se, n = newey_west(g["fund_return"].to_numpy(float), g["benchmark_return"].to_numpy(float))
    rows.append({"manager": name, "months": n, "alpha": round(a, 6), "alpha_se": round(se, 6)})
table = pd.DataFrame(rows).sort_values("manager").reset_index(drop=True)
if "--write" in sys.argv:
    for folder in ("B5.4", "B5.4/apply", "B5.4/master", "B5.5/apply", "B5.5/master"):
        target = ROOT / "content/lessons/B5" / folder / "files"
        target.mkdir(parents=True, exist_ok=True)
        table.to_csv(target / "review_table.csv", index=False)
print(table.to_string())
y, s = table["alpha"].to_numpy(), table["alpha_se"].to_numpy()
names = list(table["manager"])
SH, GR = names.index("Shearwater Global Growth"), names.index("Greenshank Equity Income")


def profile(tau):
    v = s**2 + tau**2
    mu = np.sum(y / v) / np.sum(1 / v)
    return mu, -0.5 * np.sum(np.log(2 * np.pi * v) + (y - mu) ** 2 / v)


best = optimize.minimize_scalar(lambda t: -profile(t)[1], bounds=(0, 0.2), method="bounded", options={"xatol": 1e-12})
tau_eb = best.x
mu_eb, ll_eb = profile(tau_eb)
B = s**2 / (s**2 + tau_eb**2)
post = B * mu_eb + (1 - B) * y
post_sd = np.sqrt(1 / (1 / s**2 + 1 / tau_eb**2))
print(f"EB: mu {mu_eb:.5f} tau {tau_eb:.5f} loglik {ll_eb:.4f}; loglik at tau 0 {profile(0)[1]:.4f} (mu {profile(0)[0]:.5f}), "
      f"at 0.005 {profile(0.005)[1]:.4f}, 0.02 {profile(0.02)[1]:.4f}")
for j in (SH, GR, names.index("Wigeon Frontier Markets"), names.index("Nightjar Asia Growth")):
    print(f"  {names[j]}: raw {y[j]:.4f} (se {s[j]:.4f}) weight on group {B[j]:.3f} -> {post[j]:.4f} (sd {post_sd[j]:.4f}), "
          f"P(>0) {stats.norm.sf(0, post[j], post_sd[j]):.3f}")
print("  top by raw:", names[int(np.argmax(y))], "top by pooled:", names[int(np.argmax(post))])
print(f"  raw spread of alphas (sd ddof=1) {y.std(ddof=1):.4f}; pooled spread {post.std(ddof=1):.4f}")

GRID = np.arange(0, 0.08 + 1e-12, 0.0005)


def full_bayes(scale):
    """Posterior over the tau grid (half-normal prior, flat mu), and each manager's mean and P(a_j > 0)."""
    logw, parts = [], []
    for tau in GRID:
        v = s**2 + tau**2
        V = 1 / np.sum(1 / v)
        m = V * np.sum(y / v)
        logw.append(stats.halfnorm.logpdf(tau, scale=scale) + 0.5 * math.log(V) - 0.5 * np.sum(np.log(v))
                    - 0.5 * np.sum((y - m) ** 2 / v))
        Bj = s**2 / v
        mean = Bj * m + (1 - Bj) * y
        var = s**2 * tau**2 / v + Bj**2 * V
        parts.append((m, V, mean, var))
    w = np.exp(np.array(logw) - max(logw))
    w /= w.sum()
    mu = sum(wi * p[0] for wi, p in zip(w, parts))
    means = sum(wi * p[2] for wi, p in zip(w, parts))
    ppos = sum(wi * stats.norm.sf(0, p[2], np.sqrt(p[3])) for wi, p in zip(w, parts))
    return w, mu, means, ppos, parts


for scale in (0.005, 0.02, 0.05):
    w, mu, means, ppos, parts = full_bayes(scale)
    tau_mean = float(w @ GRID)
    print(f"full Bayes, half-normal scale {scale}: E[tau] {tau_mean:.5f}, P(tau < 0.005) {w[GRID < 0.005].sum():.3f}, "
          f"E[mu] {mu:.5f}; Shearwater {means[SH]:.4f} P>0 {ppos[SH]:.3f}; Greenshank {means[GR]:.4f} P>0 {ppos[GR]:.3f}; "
          f"top {names[int(np.argmax(means))]}")

# posterior predictive check: T = the best raw alpha, under full Bayes with scale 0.02
w, mu, means, ppos, parts = full_bayes(0.02)
T = y.max()
nodes, weights = np.polynomial.hermite_e.hermegauss(80)
p_full = 0.0
for wi, tau, (m, V, _, _) in zip(w, GRID, parts):
    mus = m + math.sqrt(V) * nodes
    inner = 1 - np.prod(stats.norm.cdf((T - mus[:, None]) / np.sqrt(s**2 + tau**2)), axis=1)
    p_full += wi * float(weights @ inner) / math.sqrt(2 * math.pi)
p_eb = 1 - np.prod(stats.norm.cdf((T - mu_eb) / np.sqrt(s**2 + tau_eb**2)))
print(f"PPC best raw alpha {T:.4f}: full Bayes p {p_full:.4f}; EB plug-in p {p_eb:.4f}")
T2 = np.max(np.abs(y - mu_eb) / np.sqrt(s**2 + tau_eb**2))
print(f"  max standardised distance from the group under EB: {T2:.3f}, p {1 - (2 * stats.norm.cdf(T2) - 1) ** 20:.4f}")

# Kittiwake (B4.11): posterior N(0.0142, 0.0192^2) for annual alpha; predictive for next year's annual active return
rec = pd.read_csv(ROOT / "content/lessons/B4/B4.11/implement/files/kittiwake_record.csv")
active = (rec["fund_return"] - rec["benchmark_return"]).to_numpy()
est = 12 * active.mean()
te = active.std(ddof=1) * math.sqrt(12)
se = te / math.sqrt(len(active) / 12)
prec = 1 / 0.02**2 + 1 / se**2
m1, s1 = (est / se**2) / prec, prec**-0.5
pred_sd = math.sqrt(s1**2 + te**2)
print(f"Kittiwake: estimate {est:.4f} te {te:.4f} posterior {m1:.4f} sd {s1:.4f}; predictive sd {pred_sd:.4f}; "
      f"P(next year's active return > 0.015) {stats.norm.sf(0.015, m1, pred_sd):.3f} vs P(alpha > 0.015) {stats.norm.sf(0.015, m1, s1):.3f}; "
      f"P(next year > 0) {stats.norm.sf(0, m1, pred_sd):.3f}; 90% predictive interval {stats.norm.ppf([0.05, 0.95], m1, pred_sd).round(4)}")
hits = int((active > 0).sum())
bb = stats.betabinom(12, 10 + hits, 10 + 12 - hits)
print(f"  hits {hits}: Beta({10 + hits}, {22 - hits}); next 12 months P(>= 9 hits) {bb.sf(8):.3f}, P(<= 6) {bb.cdf(6):.3f}, "
      f"mean {bb.mean():.2f}; binomial at the posterior mean: P(>= 9) {stats.binom(12, (10 + hits) / 32).sf(8):.3f}")
# PPC under the normal model for the hits: replicate 12 months with monthly mean alpha/12 and sd te/sqrt(12)
mu_draws = np.linspace(-0.2, 0.25, 4001)
dens = stats.norm.pdf(mu_draws, m1, s1)
dens /= dens.sum()
p_hit = stats.norm.sf(0, mu_draws / 12, te / math.sqrt(12))
p11 = float(dens @ stats.binom(12, p_hit).sf(hits - 1))
print(f"  PPC: P(replicated hits >= {hits}) = {p11:.4f}")
