import json

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_m = json.load(open("manifest.json"))["transition_matrix"]
ORDER, P_TRUE = _m["order"], np.array(_m["daily"])
STATES = pd.read_csv("regimes.csv")["regime"].tolist()


def counts_ref(states, order):
    """A dictionary of pairs, then laid out in the given order."""
    tally = {}
    for a, b in zip(states, states[1:]):
        tally[(a, b)] = tally.get((a, b), 0) + 1
    return np.array([[tally.get((a, b), 0) for b in order] for a in order])


def stationary_ref(P):
    """The eigenvector of P' for the eigenvalue closest to one, scaled to sum to one."""
    values, vectors = np.linalg.eig(np.asarray(P, dtype=float).T)
    v = np.real(vectors[:, np.argmin(np.abs(values - 1))])
    return v / v.sum()


def frame(s, name, args, label, order):
    got = s.call(name, *args)
    expect.true(isinstance(got, pd.DataFrame), f"`{name}({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(list(got.index), list(order), what=f"list({name}({label}).index)")
    expect.equal(list(got.columns), list(order), what=f"list({name}({label}).columns)")
    return got


def vector(s, name, P, label, k):
    got = np.asarray(s.call(name, P), dtype=float).ravel()
    expect.true(got.shape == (k,), f"`{name}({label})` should give {k} numbers, but gave {short(got)}.")
    return got


@check("transition_counts: the firm's regime path", concept="stat.markov_chains",
       feedback="Walk through consecutive pairs of days, (day t, day t + 1), and count each pair under its from-state's "
       "row and its to-state's column, in the order given. 783 days make 782 transitions.")
def counts(s):
    got = frame(s, "transition_counts", (STATES, ORDER), "states, order", ORDER)
    want = counts_ref(STATES, ORDER)
    expect.true(np.array_equal(got.to_numpy(), want), f"`transition_counts(states, order)` gave\n{got.to_numpy()}\nbut the path's counts are\n{want}.")


@check("transition_counts: any order, and states the path never visits", category="edge", concept="stat.markov_chains",
       feedback="Rows are the state on one day and columns the state on the next. Lay the table out in the order you are "
       "given, not alphabetically or by first appearance, and keep a row and a column of zeros for a state that never "
       "occurs.")
def counts_order(s):
    path = ["calm", "bull", "bull", "calm", "bull", "calm"]
    order = ["calm", "bear", "bull"]
    got = frame(s, "transition_counts", (path, order), "a short path, ['calm', 'bear', 'bull']", order)
    want = counts_ref(path, order)
    expect.true(np.array_equal(got.to_numpy(), want), f"`transition_counts(...)` gave\n{got.to_numpy()}\nbut should be\n{want}.")
    path = ["calm", "bull", "bear", "calm", "bull"]
    got = frame(s, "transition_counts", (path, order), "a path that cycles calm, bull, bear", order)
    want = counts_ref(path, order)
    expect.true(np.array_equal(got.to_numpy(), want), f"`transition_counts(...)` gave\n{got.to_numpy()}\nbut should be\n{want}.")


@check("transition_matrix: counts over moves out", concept="stat.markov_chains",
       feedback="Each row is the row's counts divided by their sum, the number of moves out of that state: the maximum "
       "likelihood estimate. Every row then sums to one.")
def matrix(s):
    got = frame(s, "transition_matrix", (STATES, ORDER), "states, order", ORDER)
    c = counts_ref(STATES, ORDER)
    want = c / c.sum(axis=1, keepdims=True)
    expect.true(np.allclose(got.to_numpy(dtype=float), want, rtol=1e-12, atol=1e-15),
                f"`transition_matrix(states, order)` gave\n{got.to_numpy().round(4)}\nbut should be\n{want.round(4)}.")


@check("transition_matrix: a state never left has no estimate", category="edge", concept="stat.markov_chains",
       feedback="A state that is never followed by another day (it never occurs, or only on the last day) has no moves "
       "out, so its row cannot be estimated: fill it with NaN rather than zeros or an error.")
def matrix_nan(s):
    path = ["calm", "calm", "bull", "calm", "bear"]
    order = ["bull", "bear", "calm"]
    got = frame(s, "transition_matrix", (path, order), "a path that ends in its only bear day", order)
    values = got.to_numpy(dtype=float)
    expect.true(np.isnan(values[1]).all(), f"The bear row should be NaN, but it is {values[1]}.")
    expect.true(np.allclose(values[[0, 2]], [[0, 0, 1], [1 / 3, 1 / 3, 1 / 3]]),
                f"The other rows should be [0, 0, 1] and [1/3, 1/3, 1/3], but are {values[[0, 2]].round(4)}.")


@check("stationary_distribution: the regime model", concept="stat.stationary_distribution",
       feedback="Solve pi P = pi together with sum(pi) = 1: a left eigenvector of P for the eigenvalue 1, or a linear "
       "system. The answer must sum to one and leave pi P equal to pi.")
def stationary(s):
    got = vector(s, "stationary_distribution", P_TRUE.copy(), "the model's matrix", 4)
    want = stationary_ref(P_TRUE)
    for i in range(4):
        expect.close(got[i], want[i], tol=1e-9, what=f"stationary_distribution(the model's matrix)[{i}]")


@check("stationary_distribution: a chain that cycles", category="edge", concept="la.power_iteration",
       feedback="A chain that alternates between states has a stationary distribution, but repeated multiplication "
       "from a starting vector never settles on it: it oscillates. Solve the linear system, or take the eigenvector, "
       "instead of iterating.")
def periodic(s):
    P = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]])
    got = vector(s, "stationary_distribution", P, "a three-state cycle", 3)
    expect.true(np.allclose(got, [1 / 3] * 3, atol=1e-9), f"`stationary_distribution(a three-state cycle)` gave {got}; it is [1/3, 1/3, 1/3].")
    P = np.array([[0.0, 1.0], [0.4, 0.6]])
    got = vector(s, "stationary_distribution", P, "[[0, 1], [0.4, 0.6]]", 2)
    expect.true(np.allclose(got, [2 / 7, 5 / 7], atol=1e-9), f"`stationary_distribution([[0, 1], [0.4, 0.6]])` gave {got}; it is [2/7, 5/7].")


@check("stationary_distribution: the path's own matrix", concept="la.eigen",
       feedback="The same method on the estimated matrix: its stationary distribution is close to the share of days the "
       "path spent in each regime.")
def stationary_path(s):
    c = counts_ref(STATES, ORDER)
    P = c / c.sum(axis=1, keepdims=True)
    got = vector(s, "stationary_distribution", P, "the estimated matrix", 4)
    want = stationary_ref(P)
    for i in range(4):
        expect.close(got[i], want[i], tol=1e-9, what=f"stationary_distribution(the estimated matrix)[{i}]")


@check("expected_spells: one over the chance of leaving", concept="stat.markov_chains",
       feedback="A spell continues each step with probability p_ii, so its length is geometric with mean 1 / (1 - p_ii). "
       "A state that is never left (p_ii = 1) has an infinite expected spell: return `np.inf`, not an error.")
def spells(s):
    got = vector(s, "expected_spells", P_TRUE.copy(), "the model's matrix", 4)
    for i, want in enumerate(1 / (1 - np.diag(P_TRUE))):
        expect.close(got[i], want, kind="closed_form", what=f"expected_spells(the model's matrix)[{i}]")
    got = vector(s, "expected_spells", np.array([[1.0, 0.0], [0.5, 0.5]]), "[[1, 0], [0.5, 0.5]]", 2)
    expect.true(np.isinf(got[0]) and got[0] > 0 and abs(got[1] - 2) < 1e-12,
                f"`expected_spells([[1, 0], [0.5, 0.5]])` gave {got}; it is [inf, 2].")


@check("Nothing passed in is changed", category="quality", concept="stat.markov_chains",
       feedback="Build new arrays and tables; never edit the caller's list of states or matrix in place.")
def no_mutation(s):
    s.expect_no_mutation("transition_matrix", list(STATES[:50]), list(ORDER))
    s.expect_no_mutation("stationary_distribution", P_TRUE.copy())
    s.expect_no_mutation("expected_spells", P_TRUE.copy())
