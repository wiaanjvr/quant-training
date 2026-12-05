import numpy as np
import pandas as pd

from qcheck import check, expect, short

P = pd.read_csv("rating_matrix.csv", index_col=0)
RATINGS = list(P.index)
BELOW = ["BB", "B", "CCC", "D"]
_b = pd.read_csv("bonds.csv")
ISSUERS = _b[_b["kind"].str.startswith("corporate")].drop_duplicates("ticker").set_index("ticker")["rating"]
FIELDS = {"issuers": "number", "expected_defaults": "number", "default_share": "number", "ig_issuers": "number",
          "ig_below_at_5": "number", "ig_ever_below": "number", "bbb_years_to_default": "number", "explanation": "text"}
TOY = pd.DataFrame([[0.8, 0.15, 0.05], [0.3, 0.5, 0.2], [0.0, 0.0, 1.0]], index=["G", "W", "D"], columns=["G", "W", "D"])
# A recession year: every move towards default doubled, taken from the diagonal (constructed for the check)
STRESSED = P.copy()
for i, r in enumerate(RATINGS[:-1]):
    for j in range(i + 1, len(RATINGS)):
        STRESSED.iloc[i, j] *= 2
    STRESSED.iloc[i, i] = 0
    STRESSED.iloc[i, i] = 1 - STRESSED.iloc[i].sum()


def propagate(M, start, years):
    """Row vector propagation, one year at a time: an independent route to a row of M^years."""
    u = np.zeros(len(M))
    u[list(M.index).index(start)] = 1.0
    A = M.to_numpy(dtype=float)
    for _ in range(years):
        u = u @ A
    return u


def ever_ref(M, targets, years):
    """Survival: carry forward only the probability mass that has not yet entered a target."""
    A = M.to_numpy(dtype=float)
    hit = np.array([s in targets for s in M.index])
    out = {}
    for start in M.index:
        if start in targets:
            out[start] = 1.0
            continue
        u = np.zeros(len(M))
        u[list(M.index).index(start)] = 1.0
        entered = 0.0
        for _ in range(years):
            u = u @ A
            entered += u[hit].sum()
            u[hit] = 0.0
        out[start] = entered
    return pd.Series(out)


def time_ref(M, default="D"):
    """Expected times solve (I - Q) m = 1."""
    keep = [s for s in M.index if s != default]
    Q = M.loc[keep, keep].to_numpy(dtype=float)
    return pd.Series(np.linalg.solve(np.eye(len(keep)) - Q, np.ones(len(keep))), index=keep)


def series(s, name, args, label, index):
    got = s.call(name, *args)
    expect.true(isinstance(got, pd.Series), f"`{name}({label})` should return a Series indexed by rating, but it returned {short(got)}.")
    expect.true(set(index) <= set(got.index), f"`{name}({label})` should be indexed by {list(index)}, but its index is {list(got.index)}.")
    return got


@check("default_probability: one year and five", concept="stat.absorbing_states",
       feedback="Default is absorbing, so the probability of default within h years is the D column of the h-year "
       "matrix, the matrix power `np.linalg.matrix_power(P, h)` (never `P ** h`, which works entry by entry).")
def defaults(s):
    got = series(s, "default_probability", (P.copy(), 1), "P, 1", RATINGS)
    for r in RATINGS:
        expect.close(got[r], P.loc[r, "D"], kind="closed_form", what=f'default_probability(P, 1)["{r}"]')
    got = series(s, "default_probability", (P.copy(), 5), "P, 5", RATINGS)
    for r in RATINGS:
        expect.close(got[r], propagate(P, r, 5)[-1], kind="closed_form", what=f'default_probability(P, 5)["{r}"]')


@check("horizon_matrix keeps the labels and the rows", concept="stat.markov_chains",
       feedback="Return a DataFrame with the ratings as both index and columns, each row a probability distribution "
       "that sums to one.")
def horizon(s):
    got = s.call("horizon_matrix", P.copy(), 3)
    expect.true(isinstance(got, pd.DataFrame), f"`horizon_matrix(P, 3)` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(list(got.index), RATINGS, what="list(horizon_matrix(P, 3).index)")
    expect.equal(list(got.columns), RATINGS, what="list(horizon_matrix(P, 3).columns)")
    for r in RATINGS:
        expect.true(np.allclose(got.loc[r].to_numpy(dtype=float), propagate(P, r, 3), atol=1e-14),
                    f"Row {r} of horizon_matrix(P, 3) is not the three-year distribution from {r}.")


@check("ever_entered: falling below investment grade at any point", concept="stat.absorbing_states",
       feedback="Being below investment grade in year five misses issuers that fell and recovered. Make every target "
       "state absorbing (its row a row of the identity) and project the changed matrix; a starting rating that is "
       "already a target has probability one.")
def ever(s):
    got = series(s, "ever_entered", (P.copy(), BELOW, 5), "P, ['BB', 'B', 'CCC', 'D'], 5", RATINGS)
    want = ever_ref(P, BELOW, 5)
    for r in RATINGS:
        expect.close(got[r], want[r], kind="closed_form", what=f'ever_entered(P, below, 5)["{r}"]')


@check("years_to_default: the fundamental matrix", concept="stat.absorbing_states",
       feedback="Drop the default row and column to get Q, the moves among the other ratings; N = (I - Q)^-1 counts the "
       "expected years spent in each, and its row sums are the expected years until default.")
def years(s):
    got = series(s, "years_to_default", (P.copy(),), "P", RATINGS[:-1])
    want = time_ref(P)
    for r in RATINGS[:-1]:
        expect.close(got[r], want[r], kind="closed_form", what=f'years_to_default(P)["{r}"]')


@check("Nothing passed in is changed", category="quality", concept="stat.markov_chains",
       feedback="Make absorbing states in a copy of the matrix; never overwrite the caller's rows.")
def no_mutation(s):
    s.expect_no_mutation("ever_entered", P.copy(), list(BELOW), 5)
    s.expect_no_mutation("years_to_default", P.copy())
    s.expect_no_mutation("default_probability", P.copy(), 5)


@check("FINDINGS: the sleeve's twenty issuers", concept="stat.absorbing_states",
       feedback="Count issuers, not bonds: each corporate ticker once, at its rating. Expected defaults add up each "
       "issuer's five-year default probability; the investment-grade shares average over the A and BBB issuers only, "
       "once for being below in year five and once for ever falling below within five years.")
def findings(s):
    found = s.findings(FIELDS)
    d5 = pd.Series({r: propagate(P, r, 5)[-1] for r in RATINGS})
    below5 = pd.Series({r: propagate(P, r, 5)[RATINGS.index("BB"):].sum() for r in RATINGS})
    ever5 = ever_ref(P, BELOW, 5)
    ig = ISSUERS[~ISSUERS.isin(BELOW)]
    expect.equal(int(found["issuers"]), 20, what='FINDINGS["issuers"]')
    expect.equal(int(found["ig_issuers"]), len(ig), what='FINDINGS["ig_issuers"]')
    expect.close(found["expected_defaults"], float(d5[ISSUERS].sum()), kind="closed_form", what='FINDINGS["expected_defaults"]')
    expect.close(found["default_share"], float(d5[ISSUERS].mean()), kind="closed_form", what='FINDINGS["default_share"]')
    expect.close(found["ig_below_at_5"], float(below5[ig].mean()), kind="closed_form", what='FINDINGS["ig_below_at_5"]')
    expect.close(found["ig_ever_below"], float(ever5[ig].mean()), kind="closed_form", what='FINDINGS["ig_ever_below"]')
    expect.close(found["bbb_years_to_default"], float(time_ref(P)["BBB"]), kind="closed_form", what='FINDINGS["bbb_years_to_default"]')


@check("Hidden check", hidden=True, category="correctness", concept="stat.absorbing_states",
       feedback="A hidden case uses a three-state chain with other names whose answers can be worked out by hand. Use the "
       "labels and the default state you are given; nothing should assume eight ratings or a particular order.")
def toy(s):
    got = series(s, "years_to_default", (TOY.copy(), "D"), "a three-state chain", ["G", "W"])
    expect.close(got["G"], 1.3 / 0.11, kind="closed_form", what='years_to_default(three-state chain, "D")["G"]')
    expect.close(got["W"], 2 + 0.6 * 1.3 / 0.11, kind="closed_form", what='years_to_default(three-state chain, "D")["W"]')
    got = series(s, "ever_entered", (TOY.copy(), ["W", "D"], 2), "a three-state chain", ["G", "W", "D"])
    expect.close(got["G"], 0.2 + 0.8 * 0.2, kind="closed_form", what='ever_entered(three-state chain, ["W", "D"], 2)["G"]')
    got = series(s, "default_probability", (TOY.copy(), 2, "D"), "a three-state chain", ["G", "W", "D"])
    expect.close(got["G"], 0.05 + 0.8 * 0.05 + 0.15 * 0.2, kind="closed_form", what='default_probability(three-state chain, 2, "D")["G"]')


@check("Hidden check", hidden=True, category="correctness", concept="stat.absorbing_states",
       feedback="A hidden case uses a recession matrix in which every downward move is twice as likely. The same "
       "functions must work for any matrix whose default state is absorbing.")
def stressed(s):
    got = series(s, "ever_entered", (STRESSED.copy(), BELOW, 5), "a recession matrix", RATINGS)
    want = ever_ref(STRESSED, BELOW, 5)
    for r in RATINGS:
        expect.close(got[r], want[r], kind="closed_form", what=f'ever_entered(recession matrix, below, 5)["{r}"]')
    got = series(s, "years_to_default", (STRESSED.copy(),), "a recession matrix", RATINGS[:-1])
    want = time_ref(STRESSED)
    for r in RATINGS[:-1]:
        expect.close(got[r], want[r], kind="closed_form", what=f'years_to_default(recession matrix)["{r}"]')
