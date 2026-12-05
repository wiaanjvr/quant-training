import json
import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_m = json.load(open("manifest.json"))["transition_matrix"]
ORDER, P = _m["order"], np.array(_m["daily"])
BULL, BEAR, HV, CALM = (ORDER.index(name) for name in ("bull", "bear", "high_volatility", "calm"))
PATH = pd.read_csv("regimes.csv")["regime"].map({name: i for i, name in enumerate(ORDER)}).to_numpy()
DAYS, START = len(PATH), int(PATH[0])
FAST = np.array([[0.5, 0.3, 0.2], [0.1, 0.6, 0.3], [0.4, 0.4, 0.2]])
FIELDS = {"expected_bear_to_high_vol": "number", "prob_no_bear_to_high_vol": "number",
          "simulated_no_bear_to_high_vol": "number", "share_incomplete": "number", "bull_share_true": "number",
          "bull_share_path": "number", "bull_share_rank": "number", "bull_spell_low": "number",
          "bull_spell_high": "number", "consistent": "bool", "limitations": "text"}


def distribution(M, start, steps):
    u = np.zeros(len(M))
    u[start] = 1.0
    return u @ np.linalg.matrix_power(M, steps)


def counts_ref(M, start, days):
    """Expected counts by summing the h-step distributions: sum over t of diag(u_t) M."""
    total = np.zeros(len(M))
    for t in range(days - 1):
        total += distribution(M, start, t)
    return total[:, None] * M


def never_ref(M, start, days, i, j):
    """Forward recursion on the probability mass that has not yet made the move from i to j."""
    k = len(M)
    alive = np.zeros(k)
    alive[start] = 1.0
    for _ in range(days - 1):
        nxt = alive @ M
        nxt[j] -= alive[i] * M[i, j]
        alive = nxt
    return float(alive.sum())


def stationary_ref(M):
    values, vectors = np.linalg.eig(M.T)
    v = np.real(vectors[:, np.argmin(np.abs(values - 1))])
    return v / v.sum()


def simulated(s, M, start, days, n, seed, label):
    got = np.asarray(s.call("simulate_paths", M, start, days, n, np.random.default_rng(seed)))
    expect.true(got.shape == (n, days), f"`simulate_paths({label})` should have shape ({n}, {days}), but has {got.shape}.")
    expect.true(np.issubdtype(got.dtype, np.integer) or np.all(got == np.round(got)),
                f"`simulate_paths({label})` should hold whole-number state positions.")
    got = got.astype(int)
    expect.true(np.all(got[:, 0] == start), f"Every path from `simulate_paths({label})` should start in state {start}.")
    expect.true(got.min() >= 0 and got.max() < len(M), f"`simulate_paths({label})` holds positions outside 0 to {len(M) - 1}.")
    return got


@check("simulate_paths: the right distribution day by day", concept="stat.markov_chains",
       feedback="Each path starts in `start` on day 0, and each later day is drawn from the row of P for the previous "
       "day's state. Across many paths the share in each state on day h must match the start's row of P to the power h.")
def distribution_by_day(s):
    n = 20_000
    got = simulated(s, FAST, 2, 12, n, 20261241, "a three-state chain, start 2, 12 days, 20,000 paths")
    for h in (1, 4, 11):
        want = distribution(FAST, 2, h)
        for state in range(3):
            share = float((got[:, h] == state).mean())
            expect.estimate(share, want[state], math.sqrt(want[state] * (1 - want[state]) / n),
                            what=f"the share of paths in state {state} on day {h}")


@check("simulate_paths: the regime model's transitions", concept="stat.markov_chains",
       feedback="On average over many paths, each kind of transition must occur as often as the model expects. The "
       "next state depends only on the current one, drawn from that state's row.")
def regime_transitions(s):
    n = 2000
    got = simulated(s, P, CALM, 300, n, 20261242, "the regime model, from calm, 300 days, 2,000 paths")
    want = counts_ref(P, CALM, 300)
    per_path = np.zeros((n, 4, 4))
    for row, path in enumerate(got):
        np.add.at(per_path[row], (path[:-1], path[1:]), 1)
    for i, j in ((CALM, CALM), (CALM, BULL), (BULL, BEAR), (HV, CALM)):
        values = per_path[:, i, j]
        se = max(float(values.std(ddof=1)), 1e-9) / math.sqrt(n)
        expect.estimate(float(values.mean()), want[i, j], se, what=f"the average number of {ORDER[i]} to {ORDER[j]} moves")


@check("simulate_paths draws only from rng", category="quality", concept="se.reproducibility",
       feedback="Draw every day from the `rng` you are given, so that a seed reproduces the paths.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulate_paths"), "`simulate_paths` draws from global random state.")
    s.expect_reproducible("simulate_paths", FAST, 0, 20, 30)


@check("expected_counts: exact, from the day-by-day distributions", concept="stat.markov_chains",
       feedback="The expected number of i to j moves is the sum, over the days that start a move (all but the last), of "
       "the probability of being in i that day times p_ij. A path of `days` days has days - 1 moves.")
def exact_counts(s):
    got = np.asarray(s.call("expected_counts", P.copy(), START, DAYS), dtype=float)
    want = counts_ref(P, START, DAYS)
    expect.true(got.shape == (4, 4), f"`expected_counts(P, calm, 783)` should be a 4 by 4 array, but has shape {got.shape}.")
    expect.true(np.allclose(got, want, rtol=1e-9, atol=1e-12), f"`expected_counts(P, calm, 783)` gave\n{got.round(3)}\nbut should be\n{want.round(3)}.")
    expect.close(got.sum(), DAYS - 1, kind="closed_form", what="expected_counts(P, calm, 783).sum()")


@check("prob_never: a transition that never happens", concept="stat.absorbing_states",
       feedback="Redirect the move from i to j into a new absorbing state; the probability that a path of `days` days "
       "never makes the move is the probability of not having been absorbed after days - 1 steps.")
def never(s):
    got = s.call("prob_never", P.copy(), START, DAYS, BEAR, HV)
    expect.close(got, never_ref(P, START, DAYS, BEAR, HV), kind="closed_form", what="prob_never(P, calm, 783, bear, high_volatility)")
    got = s.call("prob_never", FAST.copy(), 0, 6, 1, 2)
    expect.close(got, never_ref(FAST, 0, 6, 1, 2), kind="closed_form", what="prob_never(three-state chain, 0, 6, 1, 2)")


@check("FINDINGS: what three years of the model look like", concept="stat.stationary_distribution",
       feedback="The exact figures come from expected_counts, prob_never and the model's stationary distribution; the "
       "simulated ones from simulate_paths(P, calm, 783, 4000, np.random.default_rng(20261240)). Bull shares are shares "
       "of days; a path is incomplete if some regime is never followed by another day; spells are 1 / (1 - p) with p "
       "the estimated chance of staying in bull, over the paths that leave bull at least once.")
def findings(s):
    found = s.findings(FIELDS)
    expect.close(found["expected_bear_to_high_vol"], counts_ref(P, START, DAYS)[BEAR, HV], kind="closed_form",
                 what='FINDINGS["expected_bear_to_high_vol"]')
    exact_none = never_ref(P, START, DAYS, BEAR, HV)
    expect.close(found["prob_no_bear_to_high_vol"], exact_none, kind="closed_form", what='FINDINGS["prob_no_bear_to_high_vol"]')
    expect.close(found["bull_share_true"], stationary_ref(P)[BULL], tol=1e-9, what='FINDINGS["bull_share_true"]')
    path_share = float((PATH == BULL).mean())
    expect.close(found["bull_share_path"], path_share, kind="closed_form", what='FINDINGS["bull_share_path"]')
    paths = simulated(s, P, START, DAYS, 4000, 20261240, "P, calm, 783, 4000, rng")
    counts = np.zeros((4000, 4, 4))
    for row, path in enumerate(paths):
        np.add.at(counts[row], (path[:-1], path[1:]), 1)
    none = float((counts[:, BEAR, HV] == 0).mean())
    expect.estimate(none, exact_none, math.sqrt(exact_none * (1 - exact_none) / 4000), what="the simulated share with no bear to high-volatility move")
    expect.close(found["simulated_no_bear_to_high_vol"], none, kind="closed_form", what='FINDINGS["simulated_no_bear_to_high_vol"]')
    expect.close(found["share_incomplete"], float((counts.sum(axis=2) == 0).any(axis=1).mean()), kind="closed_form",
                 what='FINDINGS["share_incomplete"]')
    rank = float(((paths == BULL).mean(axis=1) <= path_share).mean())
    expect.close(found["bull_share_rank"], rank, kind="closed_form", what='FINDINGS["bull_share_rank"]')
    out = counts[:, BULL].sum(axis=1)
    left = out > counts[:, BULL, BULL]
    spells = out[left] / (out[left] - counts[left, BULL, BULL])
    expect.close(found["bull_spell_low"], float(np.quantile(spells, 0.05)), kind="closed_form", what='FINDINGS["bull_spell_low"]')
    expect.close(found["bull_spell_high"], float(np.quantile(spells, 0.95)), kind="closed_form", what='FINDINGS["bull_spell_high"]')
    expect.true(bool(found["consistent"]) == (0.025 <= rank <= 0.975),
                'FINDINGS["consistent"] should say whether the path\'s bull share is an ordinary result for the model: its rank among the simulated paths is ' + f"{rank:.3f}.")


@check("Hidden check", hidden=True, category="correctness", concept="stat.markov_chains",
       feedback="A hidden case asks for the expected counts and never-probabilities on another chain, start and length. "
       "Nothing should assume four regimes, a start in calm or 783 days.")
def other_chain(s):
    got = np.asarray(s.call("expected_counts", FAST.copy(), 1, 9), dtype=float)
    expect.true(got.shape == (3, 3) and np.allclose(got, counts_ref(FAST, 1, 9), rtol=1e-9, atol=1e-12),
                "expected_counts on a hidden chain does not match.")
    for i, j in ((0, 0), (2, 1)):
        expect.close(s.call("prob_never", FAST.copy(), 1, 9, i, j), never_ref(FAST, 1, 9, i, j), kind="closed_form",
                     what="prob_never on a hidden chain")


@check("Hidden check", hidden=True, category="edge", concept="stat.absorbing_states",
       feedback="A hidden case asks about staying put: the probability that a path never moves from a state to itself, "
       "that is, never spends two days in a row there. Redirecting the move i to i works the same way as any other.")
def self_move(s):
    got = s.call("prob_never", P.copy(), START, 40, BULL, BULL)
    expect.close(got, never_ref(P, START, 40, BULL, BULL), kind="closed_form", what="prob_never(P, calm, 40, bull, bull)")
