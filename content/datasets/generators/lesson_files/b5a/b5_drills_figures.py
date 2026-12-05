"""Figures quoted in the B5.1, B5.3, B5.4 and B5.5 review drills (B5.2's are in b5_2_drills_figures.py).

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/b5a/b5_drills_figures.py
"""
import math

import numpy as np
from scipy import stats

# b5_1_custodian_breaks
counts = [2, 0, 1, 3, 1, 4, 2, 0, 2, 1, 5, 2, 1, 0, 3, 2, 1, 2, 3, 2]
rate = np.mean(counts)
se = math.sqrt(rate / len(counts))
print(f"breaks: total {sum(counts)}, rate {rate}, se {se:.4f}, 95% {rate - 1.96 * se:.2f} to {rate + 1.96 * se:.2f}")
# b5_1_model_shortlist
ll, k, n = [210.0, 212.5, 214.0], [2, 2, 3], 120
print("AIC", [2 * a - 2 * b for b, a in zip(ll, k)], "BIC", [round(a * math.log(n) - 2 * b, 2) for b, a in zip(ll, k)],
      "ln 120", round(math.log(n), 3))
# b5_3_feed_status
P = np.array([[0.94, 0.05, 0.01], [0.50, 0.40, 0.10], [0.30, 0.20, 0.50]])
A = np.vstack([P.T - np.eye(3), np.ones(3)])
print("feed long run", np.linalg.lstsq(A, np.r_[0, 0, 0, 1.0], rcond=None)[0].round(4), "outage", 1 / (1 - P[2, 2]))
# b5_3_client_tenure
P = np.array([[0.80, 0.12, 0.05, 0.03], [0.10, 0.75, 0.10, 0.05], [0.02, 0.08, 0.78, 0.12], [0, 0, 0, 1.0]])
print("years with us", np.linalg.inv(np.eye(3) - P[:3, :3]).sum(axis=1).round(2), "first spell growing", 1 / (1 - 0.8))
# b5_4_failed_trades
dist = stats.betabinom(60, 4, 166)
print(f"failed trades: mean {dist.mean():.3f}, P(>=3) {dist.sf(2):.3f}; plug-in binomial {stats.binom(60, 4 / 170).sf(2):.3f}")
# b5_4_adviser_scores
means, ses = [9.1, 7.9, 6.8, 7.5], [0.9, 0.2, 0.6, 0.15]
print("pooled scores", [round((7.6 / 0.16 + m / s**2) / (1 / 0.16 + 1 / s**2), 3) for m, s in zip(means, ses)])
# b5_5_chain_error
rng = np.random.default_rng(20261289)
chain = np.zeros(30_000)
for t in range(1, 30_000):
    chain[t] = 0.95 * chain[t - 1] + rng.standard_normal()
d = chain - chain.mean()
total = 0.0
for lag in range(1, len(d)):
    rho = d[:-lag] @ d[lag:] / (d @ d)
    if rho <= 0:
        break
    total += rho
ess = len(d) / (1 + 2 * total)
print(f"chain error: ESS {ess:.0f}, honest se {chain.std(ddof=1) / math.sqrt(ess):.4f}, naive {chain.std(ddof=1) / math.sqrt(len(d)):.4f}")
# b5_5_log_scale: Gamma(3, scale 0.1) has mean 0.3; without the Jacobian the target is Gamma(2, scale 0.1), mean 0.2
print("log scale: mean with Jacobian 0.3, without 0.2")
