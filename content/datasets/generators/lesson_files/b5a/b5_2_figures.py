"""B5.2 Monte Carlo methods: every figure quoted in the lesson's prose, questions and debriefs.

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/b5a/b5_2_figures.py

The note: a one-year growth factor G = exp(M + S Z) with M = 0.05 and S = 0.18; the note pays max(G - 1, 0).
The portfolio: Ingrid's balanced sleeve of four USD funds from v1/finance/fund_prices.csv (daily NAV returns,
net of the funds' charges), weights MWEI 0.40, HAEF 0.15, SGBE 0.35, KGLD 0.10; mean and sample covariance
(ddof=1) of the 782 daily simple returns. Nothing is written; the script only prints.
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import integrate, stats

M, S = 0.05, 0.18
pay = lambda z: np.maximum(np.exp(M + S * z) - 1, 0.0)
grow = lambda z: np.exp(M + S * z)
phi = stats.norm.pdf


def E(f):
    return integrate.quad(lambda z: f(z) * phi(z), -12, 12, limit=400, points=[-M / S])[0]


exact = math.exp(M + S**2 / 2) * stats.norm.cdf(M / S + S) - stats.norm.cdf(M / S)
var_f = E(lambda z: pay(z) ** 2) - exact**2
mean_g = math.exp(M + S**2 / 2)
var_g = math.exp(2 * M + S**2) * (math.exp(S**2) - 1)
cov_fg = E(lambda z: pay(z) * grow(z)) - exact * mean_g
gamma = cov_fg / var_g
var_cv = var_f - cov_fg**2 / var_g
pair = lambda z: (pay(z) + pay(-z)) / 2
var_pair = E(lambda z: pair(z) ** 2) - exact**2
rho = (2 * var_pair - var_f) / var_f        # Var(pair) = Var(f)(1 + rho)/2
print(f"note: exact {exact:.6f}, sd of payoff {math.sqrt(var_f):.5f}, corr(f, G) {cov_fg / math.sqrt(var_f * var_g):.4f}, "
      f"gamma* {gamma:.5f}, corr(f(Z), f(-Z)) {rho:.4f}")
n = 200_000
print(f"  plain se at n={n}: {math.sqrt(var_f / n):.6f}")
print(f"  antithetic se at {n // 2} pairs: {math.sqrt(var_pair / (n // 2)):.6f}; variance ratio at equal evaluations "
      f"{(var_f / n) / (var_pair / (n // 2)):.2f}")
print(f"  control-variate se at n={n}: {math.sqrt(var_cv / n):.6f}; variance ratio {var_f / var_cv:.2f}")
print(f"  Var(f(Z) + f(-Z) halved) / Var(f) = {var_pair / var_f:.4f}")
print(f"  symmetric payoff z^2: antithetic pair = z^2, sd sqrt(2) = {math.sqrt(2):.4f}")
# paths for a standard error of 0.0001 on the note
print(f"  plain paths for se 0.0001: {var_f / 1e-8:,.0f}; with the control variate: {var_cv / 1e-8:,.0f}")

D = Path(__file__).resolve().parents[3] / "v1"
navs = pd.read_csv(D / "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
R = navs[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().dropna()
w = np.array([0.40, 0.15, 0.35, 0.10])
mu, cov = R.mean().to_numpy(), R.cov().to_numpy()
m, sd = w @ mu, math.sqrt(w @ cov @ w)
L = np.linalg.cholesky(cov)
print(f"portfolio: daily mean {m:.6f}, sd {sd:.6f} (annualised vol {sd * math.sqrt(252):.4f}); correlations\n{R.corr().round(2)}")
print("L =\n", L.round(6))
u = 0.0125
c = (-u - m) / sd
p = stats.norm.cdf(c)
print(f"loss {u}: c = {c:.4f}, exact p = {p:.6f} (one day in {1 / p:.0f}); empirical share {(R.to_numpy() @ w <= -u).mean():.4f}")
for paths in (1_000_000, 100_000):
    print(f"  plain se at {paths:,}: {math.sqrt(p * (1 - p) / paths):.3e}, relative {math.sqrt((1 - p) / (p * paths)):.4f}")
# importance sampling with the optimal mean shift delta = c * a / |a|, a = L' w
a = L.T @ w
delta = c * a / np.linalg.norm(a)
# exact second moment of the IS estimator: E_f[1{Z.a_hat <= c} exp(-delta.Z + |delta|^2/2)] in one dimension
second = math.exp(c**2) * stats.norm.cdf(2 * c)
var_is = second - p**2
print(f"  shift delta = {delta.round(4)}, |delta| = {np.linalg.norm(delta):.4f}")
print(f"  IS variance per path {var_is:.4e} vs plain {p * (1 - p):.4e}: ratio {p * (1 - p) / var_is:.1f}")
print(f"  IS se at 100,000: {math.sqrt(var_is / 1e5):.3e}; plain paths for that se {p * (1 - p) / (var_is / 1e5):,.0f}")
rng = np.random.default_rng(20261215)
z = rng.standard_normal((100_000, 4)) + delta
hit = (mu + z @ L.T) @ w <= -u
y = hit * np.exp(-z @ delta + delta @ delta / 2)
print(f"  one IS run (seed 20261215, 100,000 paths): {y.mean():.6f} se {y.std(ddof=1) / math.sqrt(1e5):.3e}")
# a shift too far
for k in (0.5, 1.0, 1.5, 2.0, 3.0):
    sec = math.exp((k * c) ** 2) * stats.norm.cdf(c + k * c)
    print(f"  shift {k} x optimal: variance ratio {p * (1 - p) / (sec - p ** 2):.1f}")

# Master: Student t with 4 degrees of freedom, the same covariance; a 2% daily loss
nu, u2 = 4.0, 0.02
scale = sd * math.sqrt((nu - 2) / nu)
pt = stats.t.cdf((-u2 - m) / scale, nu)
pn = stats.norm.cdf((-u2 - m) / sd)
print(f"stress loss {u2}: t4 p {pt:.6f} (one day in {1 / pt:.0f}, once in {1 / (252 * pt):.2f} years), normal p {pn:.3e} "
      f"(once in {1 / (252 * pn):.1f} years), ratio {pt / pn:.1f}; empirical days {(R.to_numpy() @ w <= -u2).sum()} of {len(R)}")
target = 0.05 * pt
print(f"  target se {target:.3e}: plain paths {pt * (1 - pt) / target**2:,.0f}, a tenth {pt * (1 - pt) / target**2 / 10:,.0f}")

# Master: sensitivity of the stress probability to the degrees of freedom (B5.1 put df at 3.7, se 0.5)
for nu_ in (3.0, 3.7, 4.0, 5.0, 6.0):
    p_ = stats.t.cdf((-u2 - m) / (sd * math.sqrt((nu_ - 2) / nu_)), nu_)
    print(f"  df {nu_}: p {p_:.5f}, once in {1 / (252 * p_):.2f} years")
# importance sampling on Z alone versus on Z and W (most likely point of the joint loss region)
c2 = (-u2 - m) / sd
w_star = (nu - 2) ** 2 / (nu - 2 + c2**2)
za = c2 * math.sqrt(w_star / (nu - 2))
print(f"  most likely point: W* = {w_star:.4f} (its usual value is about {nu - 2:.0f}), z along the exposure {za:.3f}")
rng = np.random.default_rng(20261229)
k = 50_000


def joint(shift_w):
    d = (za if shift_w else c2 * math.sqrt(nu / (nu - 2)) * 0 + za) * a / np.linalg.norm(a)
    theta = w_star / (nu - 2) if shift_w else 1.0
    zz = rng.standard_normal((k, 4)) + d
    W = rng.gamma(nu / 2, 2 * theta, k)
    hit = (mu + np.sqrt((nu - 2) / W)[:, None] * (zz @ L.T)) @ w <= -u2
    lw = -zz @ d + d @ d / 2 + stats.chi2.logpdf(W, nu) - stats.gamma.logpdf(W, nu / 2, scale=2 * theta)
    y = hit * np.exp(lw)
    return y.var(ddof=1)


best_z = min(joint(False) for _ in range(3))
print(f"  variance ratio, shifting Z only (best of three runs): {pt * (1 - pt) / best_z:.1f}; shifting Z and W: "
      f"{pt * (1 - pt) / joint(True):.1f}")

# Master u3: a separate W for each fund instead of one shared W. Variances are unchanged (E[(nu - 2) / W] = 1), but every
# covariance between funds is scaled by (nu - 2) E[W^(-1/2)]^2, and coinciding extremes disappear.
from scipy import special

shrink = (nu - 2) * (special.gamma((nu - 1) / 2) / (math.sqrt(2) * special.gamma(nu / 2))) ** 2
rng = np.random.default_rng(20261299)
n_sim = 2_000_000
zz = rng.standard_normal((n_sim, 4)) @ L.T
shared = ((mu + np.sqrt((nu - 2) / rng.chisquare(nu, (n_sim, 1))) * zz) @ w <= -u2).mean()
separate = ((mu + np.sqrt((nu - 2) / rng.chisquare(nu, (n_sim, 4))) * zz) @ w <= -u2).mean()
print(f"separate W per fund: covariances scaled by {shrink:.4f}; P(2% loss) shared {shared:.5f}, separate {separate:.5f} "
      f"({n_sim:,} draws each)")
