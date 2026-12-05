"""B5.5 Markov Chain Monte Carlo: every figure quoted in the lesson's prose, questions and debriefs, and the
references the checks are built on.

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/b5a/b5_5_figures.py
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[5]
L = ROOT / "content/lessons/B5/B5.5"


def metropolis(log_target, start, step, n, rng):
    x = np.atleast_1d(np.asarray(start, float)).copy()
    lp = log_target(x)
    out, acc = np.empty((n, len(x))), 0
    for i in range(n):
        prop = x + step * rng.standard_normal(len(x))
        lq = log_target(prop)
        if math.log(rng.random()) < lq - lp:
            x, lp, acc = prop, lq, acc + 1
        out[i] = x
    return out, acc / n


def ess(x):
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    var = d @ d / n
    total = 0.0
    for lag in range(1, n):
        rho = (d[:-lag] @ d[lag:]) / n / var
        if rho <= 0:
            break
        total += rho
    return n / (1 + 2 * total)


def rhat(chains):
    chains = np.asarray(chains, float)
    m, n = chains.shape
    W = chains.var(axis=1, ddof=1).mean()
    B = n * chains.mean(axis=1).var(ddof=1)
    return math.sqrt(((n - 1) / n * W + B / n) / W)


# Kittiwake's conjugate posterior as a target
M1, S1 = 0.0142, 0.0192
log_k = lambda x: -0.5 * ((x[0] - M1) / S1) ** 2
for k in (0.5, 2.4, 10.0):
    rates = [metropolis(log_k, [M1], k * S1, 20_000, np.random.default_rng(seed))[1] for seed in range(20)]
    print(f"step {k} sd: acceptance {np.mean(rates):.4f} (sd over runs {np.std(rates):.4f}); theory "
          f"{2 / math.pi * math.atan(2 / k):.4f}")
chain, acc = metropolis(log_k, [0.2], 2.4 * S1, 20_000, np.random.default_rng(20261260))
burned = chain[2000:, 0]
print(f"one chain from 0.2: acceptance {acc:.3f}, mean {burned.mean():.5f}, sd {burned.std(ddof=1):.5f}, ESS {ess(burned):.0f} "
      f"of {len(burned)}")
small, _ = metropolis(log_k, [M1], 0.1 * S1, 20_000, np.random.default_rng(20261261))
print(f"tiny steps (0.1 sd): ESS {ess(small[:, 0]):.0f} of 20000")
# dropping rejections
kept = []
x, lp, rng = np.array([M1]), 0.0, np.random.default_rng(20261262)
for _ in range(200_000):
    prop = x + 2.4 * S1 * rng.standard_normal(1)
    lq = log_k(prop)
    if math.log(rng.random()) < lq - log_k(x):
        x = prop
        kept.append(x[0])
kept = np.array(kept)
print(f"dropping rejections: sd {kept.std():.5f} against {S1}; ratio {kept.std() / S1:.3f}")
# R-hat on chains started apart, short and long
chains = np.array([metropolis(log_k, [s0], 0.1 * S1, 2000, np.random.default_rng(100 + i))[0][:, 0]
                   for i, s0 in enumerate([-0.1, 0.0, 0.05, 0.15])])
print(f"four short sticky chains from far apart: R-hat {rhat(chains):.3f}; after discarding half: {rhat(chains[:, 1000:]):.3f}")

# The hierarchy: grid reference for (mu, tau) with a flat prior on mu and a half-normal(0.02) prior on tau
table = pd.read_csv(L / "apply/files/review_table.csv")
y, s = table["alpha"].to_numpy(), table["alpha_se"].to_numpy()
grid = np.arange(0, 0.12 + 1e-12, 0.0001)
logw, ms, Vs = [], [], []
for tau in grid:
    v = s**2 + tau**2
    V = 1 / np.sum(1 / v)
    m = V * np.sum(y / v)
    logw.append(-tau**2 / (2 * 0.02**2) + 0.5 * math.log(V) - 0.5 * np.sum(np.log(v)) - 0.5 * np.sum((y - m) ** 2 / v))
    ms.append(m)
    Vs.append(V)
w = np.exp(np.array(logw) - max(logw))
w /= w.sum()
ms, Vs = np.array(ms), np.array(Vs)
e_tau, e_mu = w @ grid, w @ ms
sd_tau = math.sqrt(w @ grid**2 - e_tau**2)
sd_mu = math.sqrt(w @ (Vs + ms**2) - e_mu**2)
print(f"hierarchy (grid): E[mu] {e_mu:.5f} sd {sd_mu:.5f}; E[tau] {e_tau:.5f} sd {sd_tau:.5f}; P(tau < 0.002) {w[grid < 0.002].sum():.4f}")

starter = (L / "apply/starter.py").read_text()          # the contractor's sampler, as delivered in the starter
contractor = {}
exec(starter[: starter.index("table = pd.read_csv")], contractor)
np.random.seed(20261263)
draws, rate = contractor["sample"](y, s, 0.02, (0.0, math.log(0.01)), (0.004, 0.5), 20_000, np.random.default_rng(20261263))
print(f"contractor as delivered: {len(draws)} draws kept of 20000, acceptance {rate:.3f}, E[mu] {draws[:, 0].mean():.5f}, "
      f"E[tau] {draws[:, 1].mean():.5f}")

# The mixture: unskilled N(0, 0.005^2), skilled N(mu_s, 0.02^2), share pi; priors pi ~ Beta(1, 4), mu_s ~ N(0.03, 0.02^2)
names = list(table["manager"])
pis = np.linspace(0.00025, 0.99975, 2000)
mus = np.linspace(-0.07, 0.17, 2401)
f0 = stats.norm.pdf(y, 0, np.sqrt(s**2 + 0.005**2))
log_like = np.zeros((len(pis), len(mus)))
skill = np.zeros((len(pis), len(mus), len(y)))
for j in range(len(y)):
    f1 = stats.norm.pdf(y[j], mus, math.sqrt(s[j] ** 2 + 0.02**2))
    mix = pis[:, None] * f1[None, :] + (1 - pis[:, None]) * f0[j]
    log_like += np.log(mix)
    skill[:, :, j] = pis[:, None] * f1[None, :] / mix
for label, logprior in (("Beta(1, 4)", stats.beta.logpdf(pis, 1, 4)[:, None]), ("flat", np.zeros((len(pis), 1)))):
    lp = log_like + logprior + stats.norm.logpdf(mus, 0.03, 0.02)[None, :]
    wt = np.exp(lp - lp.max())
    wt /= wt.sum()
    e_pi = float((wt.sum(axis=1)) @ pis)
    e_mu = float((wt.sum(axis=0)) @ mus)
    sd_mu = math.sqrt(float((wt.sum(axis=0)) @ mus**2) - e_mu**2)      # against the prior's 0.02
    probs = np.einsum("ij,ijk->k", wt, skill)
    print(f"mixture, {label}: E[pi] {e_pi:.4f}, E[mu_s] {e_mu:.4f} (sd {sd_mu:.4f}), expected skilled {probs.sum():.3f}; "
          + ", ".join(f"{names[j].split()[0]} {probs[j]:.3f}" for j in np.argsort(-probs)[:4]))
