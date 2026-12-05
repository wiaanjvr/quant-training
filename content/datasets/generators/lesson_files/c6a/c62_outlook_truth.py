"""C6.2 master: the true drawdown distributions the checks compare with, by very large simulation.

Model (c6_definitions.md section 6): daily simple returns independent and normal, mean mu/252 and standard deviation
sigma/sqrt(252); a path of `days` returns starting at 1, the start counting as the first peak. Per path: the maximum
drawdown (most negative value / running peak - 1) and the longest time under water (the longest recovery - peak, or
last date - last peak if the path ends under water; 0 if it never falls). Reports, per parameter set, the median and
10th percentile of the maximum drawdown with the densities at those points (for standard errors), P(MDD <= -0.20),
the median longest time under water with its density, and for the growth model's own parameters the share of paths at
or below its observed maximum drawdown. Seed 20261204. Run with the sandbox interpreter (takes a few minutes).
"""
import numpy as np
import pandas as pd
from scipy import stats

ROOT = "/Users/wiaanjvr/Documents/quant-training/content/lessons/C6/C6.2/files/model_values.csv"


def paths(rng, mu, sigma, days, n):
    r = rng.normal(mu / 252, sigma / np.sqrt(252), (n, days))
    v = np.concatenate([np.ones((n, 1)), np.cumprod(1 + r, axis=1)], axis=1)
    peak = np.maximum.accumulate(v, axis=1)
    dd = v / peak - 1
    mdd = dd.min(axis=1)
    at_peak = dd == 0
    idx = np.arange(days + 1)
    last = np.maximum.accumulate(np.where(at_peak, idx, 0), axis=1)
    gaps = np.where(at_peak[:, 1:], idx[1:] - last[:, :-1], 0)
    gaps = np.where(gaps > 1, gaps, 0)
    longest = np.maximum(gaps.max(axis=1), days - last[:, -1])
    return mdd, longest


def density(x, at):
    kde = stats.gaussian_kde(x[np.abs(x - at) < 6 * x.std()] if len(x) > 200_000 else x)
    return float(kde(at)[0])


def summarise(mu, sigma, days, total=400_000, chunk=20_000, seed=20261204, observed=None):
    rng = np.random.default_rng(seed)
    m, l = [], []
    for _ in range(total // chunk):
        a, b = paths(rng, mu, sigma, days, chunk)
        m.append(a)
        l.append(b)
    m, l = np.concatenate(m), np.concatenate(l)
    med, q10, ml = np.median(m), np.quantile(m, 0.10), np.median(l)
    sub = np.random.default_rng(1).choice(len(m), 100_000, replace=False)
    out = {"median_drawdown": med, "f_median": density(m[sub], med), "bad_drawdown": q10, "f_bad": density(m[sub], q10),
           "prob_20": float((m <= -0.20).mean()), "median_longest": ml, "f_longest": density(l[sub].astype(float), ml)}
    if observed is not None:
        out["observed_share"] = float((m <= observed).mean())
    return out


if __name__ == "__main__":
    v = pd.read_csv(ROOT, parse_dates=["date"]).set_index("date")["growth"]
    r = v.pct_change().dropna()
    mu, sigma = float(r.mean() * 252), float(r.std() * np.sqrt(252))
    mdd = float((v / v.cummax() - 1).min())
    print("growth mu", mu, "sigma", sigma, "mdd", mdd)
    for label, args in {"A": (0.05, 0.14, 756), "B": (0.0, 0.20, 1260), "C": (0.08, 0.08, 504)}.items():
        print(label, args, summarise(*args))
    print("growth", summarise(mu, sigma, 756, observed=mdd))
