"""B5.1 Maximum likelihood estimation: every figure quoted in the lesson's prose, questions and debriefs.

Run with the sandbox interpreter (numpy, scipy, pandas):
    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/b5a/b5_1_figures.py

Data: v1/market/index.csv (daily simple returns of the firm's index, 782 days) and v1/market/prices.csv.
Nothing is written; the script only prints.
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

D = Path(__file__).resolve().parents[3] / "v1"
level = pd.read_csv(D / "market/index.csv", parse_dates=["date"]).set_index("date")["level"]
r = level.pct_change().dropna().to_numpy()
n = len(r)


def t_fit(x):
    """Tight Nelder-Mead on (loc, log scale, log df), started from scipy's fit."""
    df0, loc0, sc0 = stats.t.fit(x)
    f = lambda p: -stats.t.logpdf(x, np.exp(p[2]), p[0], np.exp(p[1])).sum()
    res = optimize.minimize(f, [loc0, math.log(sc0), math.log(df0)], method="Nelder-Mead",
                            options=dict(xatol=1e-12, fatol=1e-13, maxiter=40000))
    return np.array([math.exp(res.x[2]), res.x[0], math.exp(res.x[1])]), -res.fun


def hessian(f, th, rel=1e-4):
    th = np.asarray(th, float)
    h = rel * np.maximum(np.abs(th), 1e-8)
    k = len(th)
    H = np.zeros((k, k))
    for i in range(k):
        for j in range(k):
            def at(a, b):
                t = th.copy()
                t[i] += a * h[i]
                t[j] += b * h[j]
                return f(t)
            H[i, j] = (at(1, 1) - at(1, -1) - at(-1, 1) + at(-1, -1)) / (4 * h[i] * h[j])
    return H


print(f"index: n = {n}, mean = {r.mean():.6f}, sd ddof=0 {r.std(ddof=0):.6f}, ddof=1 {r.std(ddof=1):.6f}, "
      f"ratio {r.std(ddof=0) / r.std(ddof=1):.5f}")
mu, sig = r.mean(), r.std(ddof=0)
ll_n = stats.norm.logpdf(r, mu, sig).sum()
ll_n1 = stats.norm.logpdf(r, mu, r.std(ddof=1)).sum()
print(f"normal: loglik {ll_n:.3f} (with ddof=1 sigma {ll_n1:.3f}, gap {ll_n - ll_n1:.5f}); "
      f"se(mu) {sig / math.sqrt(n):.6f}, se(sigma) {sig / math.sqrt(2 * n):.6f}")
th, ll_t = t_fit(r)
H = hessian(lambda p: -stats.t.logpdf(r, p[0], p[1], p[2]).sum(), th)
se = np.sqrt(np.diag(np.linalg.inv(H)))
print(f"t: df {th[0]:.4f} loc {th[1]:.6f} scale {th[2]:.6f} loglik {ll_t:.3f}; se {se.round(6)}; "
      f"implied sd {th[2] * math.sqrt(th[0] / (th[0] - 2)):.5f}; 1/sqrt(diag H) {(1 / np.sqrt(np.diag(H))).round(4)}")
C = np.linalg.inv(H)
print("t correlation of estimates df-scale:", round(C[0, 2] / math.sqrt(C[0, 0] * C[2, 2]), 3))
for ddf in (30.0, 10.0):
    print(f"   t loglik at df {ddf}, best loc/scale:",
          round(-optimize.minimize(lambda p: -stats.t.logpdf(r, ddf, p[0], math.exp(p[1])).sum(), [th[1], math.log(th[2])],
                                   method="Nelder-Mead", options=dict(xatol=1e-12, fatol=1e-12)).fun, 3))
print(f"t at df=30 with its own loc, scale: see above; at df 30 with fitted loc/scale: {stats.t.logpdf(r, 30, th[1], th[2]).sum():.3f}")
lr = 2 * (ll_t - ll_n)
print(f"LR {lr:.2f}; chi2(1) tail {stats.chi2.sf(lr, 1):.3g}")
for name, k, ll in (("normal", 2, ll_n), ("t", 3, ll_t)):
    print(f"  {name}: AIC {2 * k - 2 * ll:.2f}  BIC {k * math.log(n) - 2 * ll:.2f}")
print(f"  AIC gap {(4 - 2 * ll_n) - (6 - 2 * ll_t):.2f}, BIC gap {(2 * math.log(n) - 2 * ll_n) - (3 * math.log(n) - 2 * ll_t):.2f}, "
      f"ln n {math.log(n):.3f}")
lg = np.log1p(r)
thl, lll = t_fit(lg)
print(f"log returns: t df {thl[0]:.3f}")
q = 0.001
print(f"0.1% quantile: normal {stats.norm.ppf(q, mu, sig):.4f}, t {stats.t.ppf(q, *th):.4f}, data {np.quantile(r, q):.4f}")
print(f"1% quantile: normal {stats.norm.ppf(0.01, mu, sig):.4f}, t {stats.t.ppf(0.01, *th):.4f}, data {np.quantile(r, 0.01):.4f}")

# shares: how many prefer t by BIC
p = pd.read_csv(D / "market/prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
R = p.pct_change().dropna()
prefer = 0
dfs = []
for tk in R.columns:
    x = R[tk].to_numpy()
    a, llt = t_fit(x)
    lln = stats.norm.logpdf(x, x.mean(), x.std()).sum()
    dfs.append(a[0])
    prefer += (3 * math.log(len(x)) - 2 * llt) < (2 * math.log(len(x)) - 2 * lln)
print(f"shares preferring t by BIC: {prefer} of {R.shape[1]}; df median {np.median(dfs):.2f} range {min(dfs):.2f}-{max(dfs):.2f}")

# exceedance durations at -1.5%
u = -0.015
hits = np.flatnonzero(r <= u)
g = np.diff(hits).astype(float)
lam = 1 / g.mean()
ll_e = len(g) * math.log(lam) - lam * g.sum()
c, _, eta = stats.weibull_min.fit(g, floc=0)
ll_w = stats.weibull_min.logpdf(g, c, 0, eta).sum()
Hw = hessian(lambda p: -stats.weibull_min.logpdf(g, p[0], 0, p[1]).sum(), [c, eta])
sew = np.sqrt(np.diag(np.linalg.inv(Hw)))
lrw = 2 * (ll_w - ll_e)
print(f"exceedances at {u}: {len(hits)} days, {len(g)} gaps, mean gap {g.mean():.2f}, median {np.median(g):.0f}, "
      f"gaps of 1 day {int((g == 1).sum())}; rate {lam:.4f} se {lam / math.sqrt(len(g)):.4f}")
print(f"  weibull shape {c:.4f} (se {sew[0]:.4f}) scale {eta:.3f} (se {sew[1]:.3f}); loglik exp {ll_e:.3f} weib {ll_w:.3f}; "
      f"LR {lrw:.3f} p {stats.chi2.sf(lrw, 1):.4f}; AIC exp {2 - 2 * ll_e:.2f} weib {4 - 2 * ll_w:.2f}")
print(f"  shape z vs 1: {(c - 1) / sew[0]:.2f}; Wald p {2 * stats.norm.sf(abs(c - 1) / sew[0]):.4f}")
print(f"  share of gaps <= 5 days: data {(g <= 5).mean():.3f}, exponential {1 - math.exp(-lam * 5):.3f}")
first, last = hits[0] + 1, n - 1 - hits[-1]
print(f"  censored ends: {first} days before the first exceedance, {last} after the last")
for uu in (-0.01, -0.0125, -0.02):
    hh = np.flatnonzero(r <= uu)
    gg = np.diff(hh).astype(float)
    cc, _, ee = stats.weibull_min.fit(gg, floc=0)
    ll1 = len(gg) * math.log(1 / gg.mean()) - len(gg)
    print(f"  threshold {uu}: {len(hh)} exceedances, shape {cc:.3f}, LR {2 * (stats.weibull_min.logpdf(gg, cc, 0, ee).sum() - ll1):.2f}")

# Why the lesson says to check convergence: default L-BFGS-B on the raw (df, loc, scale) stops short of the peak.
raw = optimize.minimize(lambda p: -stats.t.logpdf(r, p[0], p[1], p[2]).sum(), [5, np.median(r), r.std()],
                        method="L-BFGS-B", bounds=[(1, 1000), (None, None), (1e-12, None)])
print(f"default L-BFGS-B on raw parameters: df {raw.x[0]:.3f}, log L short of the peak by {ll_t + raw.fun:.2f}")
