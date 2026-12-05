# Explore: one path, one draw. Nothing here is graded.
import json

import numpy as np
import pandas as pd

manifest = json.load(open("manifest.json"))["transition_matrix"]
order = manifest["order"]                           # bull, bear, high_volatility, calm
P_true = np.array(manifest["daily"])                # the matrix that generated the firm's regime path

path = pd.read_csv("regimes.csv")["regime"].map({name: i for i, name in enumerate(order)}).to_numpy()


def estimate(states, k=4):
    """Transition counts and the maximum likelihood matrix (a row is NaN if the state was never left)."""
    counts = np.zeros((k, k))
    np.add.at(counts, (states[:-1], states[1:]), 1)
    with np.errstate(invalid="ignore"):
        return counts, counts / counts.sum(axis=1, keepdims=True)


def stationary(P):
    """Solve pi P = pi with the entries summing to one (NaN if a row of P could not be estimated)."""
    if np.isnan(P).any():
        return np.full(len(P), np.nan)
    A = np.vstack([P.T - np.eye(len(P)), np.ones(len(P))])
    return np.linalg.lstsq(A, np.r_[np.zeros(len(P)), 1.0], rcond=None)[0]


def simulate(P, start, days, rng):
    """One path of `days` states drawn from P, starting in state `start`."""
    states = [start]
    for _ in range(days - 1):
        states.append(rng.choice(len(P), p=P[states[-1]]))
    return np.array(states)


counts, P_hat = estimate(path)
print(pd.DataFrame(counts, index=order, columns=order).astype(int))
print("estimated stationary:", stationary(P_hat).round(3))
print("estimated spells (days):", (1 / (1 - np.diag(P_hat))).round(1))
