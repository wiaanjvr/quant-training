import json

import numpy as np
import pandas as pd


def transition_counts(states, order):
    """How often each state (rows) was followed by each state (columns), in the given order."""
    position = {name: i for i, name in enumerate(order)}
    counts = np.zeros((len(order), len(order)), dtype=int)
    for current, following in zip(states[:-1], states[1:]):
        counts[position[current], position[following]] += 1
    return pd.DataFrame(counts, index=list(order), columns=list(order))


def transition_matrix(states, order):
    """Maximum likelihood transition probabilities: counts over moves out of each state (NaN if never left)."""
    counts = transition_counts(states, order)
    return counts.div(counts.sum(axis=1).replace(0, np.nan), axis=0)


def stationary_distribution(P):
    """The row vector pi with pi P = pi and entries summing to one, from the linear system."""
    P = np.asarray(P, dtype=float)
    k = len(P)
    A = np.vstack([P.T - np.eye(k), np.ones(k)])
    rhs = np.r_[np.zeros(k), 1.0]
    return np.linalg.lstsq(A, rhs, rcond=None)[0]


def expected_spells(P):
    """Expected spell length in each state, 1 / (1 - p_ii); infinite for a state that is never left."""
    stay = np.diag(np.asarray(P, dtype=float))
    with np.errstate(divide="ignore"):
        return np.where(stay < 1, 1 / (1 - stay), np.inf)


manifest = json.load(open("manifest.json"))["transition_matrix"]
order, P_true = manifest["order"], np.array(manifest["daily"])
states = pd.read_csv("regimes.csv")["regime"].tolist()

print(transition_counts(states, order))
P_hat = transition_matrix(states, order)
print(P_hat.round(4))
print("stationary: path", stationary_distribution(P_hat.to_numpy()).round(4), "model", stationary_distribution(P_true).round(4))
print("spells: path", expected_spells(P_hat.to_numpy()).round(1), "model", expected_spells(P_true).round(1))
