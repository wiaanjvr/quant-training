import json

import numpy as np
import pandas as pd


def simulate_paths(P, start, days, n_paths, rng):
    """n_paths paths of `days` states (positions in P's order), all starting in `start`; each day is drawn for every
    path at once by comparing one uniform per path with the cumulative probabilities of its current row."""
    P = np.asarray(P, dtype=float)
    cumulative = np.cumsum(P, axis=1)
    paths = np.empty((n_paths, days), dtype=int)
    paths[:, 0] = start
    for t in range(1, days):
        uniforms = rng.random(n_paths)
        chosen = (uniforms[:, None] > cumulative[paths[:, t - 1]]).sum(axis=1)
        paths[:, t] = np.minimum(chosen, len(P) - 1)       # guards against rows summing to a hair under one
    return paths


def expected_counts(P, start, days):
    """Exact expected transition counts: the probability of being in i on day t times p_ij, summed over the days."""
    P = np.asarray(P, dtype=float)
    today = np.zeros(len(P))                                # the distribution of the state on each day
    today[start] = 1.0
    counts = np.zeros_like(P)
    for _ in range(days - 1):
        counts += today[:, None] * P
        today = today @ P
    return counts


def prob_never(P, start, days, i, j):
    """Exact probability that a path never moves from i to j: send that move to an extra absorbing state instead,
    and find the probability of not being absorbed after days - 1 steps."""
    P = np.asarray(P, dtype=float)
    k = len(P)
    A = np.zeros((k + 1, k + 1))
    A[:k, :k] = P
    A[i, k] = P[i, j]
    A[i, j] = 0.0
    A[k, k] = 1.0
    first = np.zeros(k + 1)
    first[start] = 1.0
    return float(1 - (first @ np.linalg.matrix_power(A, days - 1))[k])


def stationary_distribution(P):
    k = len(P)
    A = np.vstack([np.asarray(P, dtype=float).T - np.eye(k), np.ones(k)])
    return np.linalg.lstsq(A, np.r_[np.zeros(k), 1.0], rcond=None)[0]


def transition_counts(path, k):
    counts = np.zeros((k, k))
    np.add.at(counts, (path[:-1], path[1:]), 1)
    return counts


manifest = json.load(open("manifest.json"))["transition_matrix"]
order, P = manifest["order"], np.array(manifest["daily"])
bull, bear, high_vol = order.index("bull"), order.index("bear"), order.index("high_volatility")
path = pd.read_csv("regimes.csv")["regime"].map({name: i for i, name in enumerate(order)}).to_numpy()
days, start, k = len(path), int(path[0]), len(order)

paths = simulate_paths(P, start, days, 4000, np.random.default_rng(20261240))
counts = [transition_counts(p, k) for p in paths]
path_share = float((path == bull).mean())
shares = (paths == bull).mean(axis=1)
spells = [c[bull].sum() / (c[bull].sum() - c[bull, bull]) for c in counts if c[bull].sum() > c[bull, bull]]
rank = float((shares <= path_share).mean())

FINDINGS = {
    "expected_bear_to_high_vol": float(expected_counts(P, start, days)[bear, high_vol]),
    "prob_no_bear_to_high_vol": prob_never(P, start, days, bear, high_vol),
    "simulated_no_bear_to_high_vol": float(np.mean([c[bear, high_vol] == 0 for c in counts])),
    "share_incomplete": float(np.mean([(c.sum(axis=1) == 0).any() for c in counts])),
    "bull_share_true": float(stationary_distribution(P)[bull]),
    "bull_share_path": path_share,
    "bull_share_rank": rank,
    "bull_spell_low": float(np.quantile(spells, 0.05)),
    "bull_spell_high": float(np.quantile(spells, 0.95)),
    "consistent": bool(0.025 <= rank <= 0.975),
    "limitations": "One three-year path holds ten regime changes. It cannot separate a long-run bull share of 50% from "
                   "anything between about 14% and 77%, says nothing about transitions rarer than one in a few hundred "
                   "days, and fixes a bull spell length only to within a factor of ten.",
}
print(FINDINGS)
