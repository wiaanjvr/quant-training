import numpy as np
import pandas as pd

from qcheck import check, expect, short

OKAFOR = ["ELB", "FEL", "VRC", "PNF", "WRH"]
_prices = pd.read_csv("prices.csv", parse_dates=["date"])
_closes = _prices.pivot(index="date", columns="ticker", values="close").sort_index()[OKAFOR]
_x = _closes.to_numpy()
BAD = pd.DataFrame(_x[1:] / _x[:-1] - 1 <= -0.02, index=_closes.index[1:], columns=OKAFOR)


def reference_conditional(bad):
    """Counts with numpy: both[a, b] / count[a]."""
    x = bad.to_numpy().astype(int)
    both = x.T @ x                                 # days on which a and b were both bad
    count = x.sum(axis=0).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = both / count[:, None]
    m[count == 0, :] = np.nan
    return pd.DataFrame(m, index=bad.columns, columns=bad.columns)


def frame(s, name, bad, what):
    got = s.call(name, bad)
    expect.true(isinstance(got, pd.DataFrame), f"`{what}` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.index) == list(bad.columns) and list(got.columns) == list(bad.columns),
                f"`{what}` should have the holdings as both index and columns, in the order of `bad`'s columns; it has "
                f"index {list(got.index)} and columns {list(got.columns)}.")
    return got


def matches(got, want, what):
    g, w = got.to_numpy(dtype=float), want.to_numpy(dtype=float)
    ok = np.allclose(g, w, rtol=1e-9, atol=1e-12, equal_nan=True)
    if not ok:
        i, j = np.argwhere(~np.isclose(g, w, rtol=1e-9, atol=1e-12, equal_nan=True))[0]
        expect.true(False, f"`{what}` row {want.index[i]}, column {want.columns[j]} should be {w[i, j]:.6g}, "
                    f"but it is {g[i, j]:.6g}.")


# Four days, independent by construction: A bad on two, B bad on two, both on one.
INDEPENDENT = pd.DataFrame({"A": [True, True, False, False], "B": [True, False, True, False]},
                           index=pd.date_range("2026-03-02", periods=4, freq="B"))
# A holding with no bad days at all.
QUIET = pd.DataFrame({"X": [True, False, True, False, True], "Y": [False] * 5, "Z": [True, True, False, False, False]},
                     index=pd.date_range("2026-03-02", periods=5, freq="B"))


@check("Rows condition, columns are the events: FEL then WRH is 17/41", concept="prob.conditional",
       feedback="Row a, column b is P(b bad | a bad): among a's bad days, the share on which b was bad too. "
       "The reverse order divides by b's bad days instead, and gives a different number.")
def orientation(s):
    got = frame(s, "conditional_matrix", BAD, "conditional_matrix(bad)")
    expect.close(got.loc["FEL", "WRH"], 17 / 41, kind="closed_form", what='conditional_matrix(bad).loc["FEL", "WRH"]')
    expect.close(got.loc["WRH", "FEL"], 17 / 94, kind="closed_form", what='conditional_matrix(bad).loc["WRH", "FEL"]')


@check("The whole conditional matrix for the Okafor five", concept="prob.conditional",
       feedback="Every entry is a count of days on which both holdings were bad, divided by the row holding's own "
       "count of bad days. The diagonal is 1: given that a was bad, a was bad.")
def okafor(s):
    got = frame(s, "conditional_matrix", BAD, "conditional_matrix(bad)")
    matches(got, reference_conditional(BAD), "conditional_matrix(bad)")


@check("A holding with no bad days has a row of NaN", category="edge", concept="prob.conditional",
       feedback="Conditioning on an event that never happened has no answer, so that row is NaN. Its column is "
       "still defined: given that another holding was bad, this one was bad on none of those days.")
def quiet(s):
    got = frame(s, "conditional_matrix", QUIET, "conditional_matrix(quiet)")
    expect.true(bool(got.loc["Y"].isna().all()), f"Row Y should be all NaN, but it is {short(list(got.loc['Y']))}.")
    matches(got, reference_conditional(QUIET), "conditional_matrix(quiet)")


@check("The lift matrix for the Okafor five, symmetric", concept="prob.independence",
       feedback="Divide each column of the conditional matrix by that column holding's unconditional share of bad "
       "days. Lift is P(a and b) / (P(a) P(b)), so row a, column b equals row b, column a.")
def lifts(s):
    got = frame(s, "lift_matrix", BAD, "lift_matrix(bad)")
    want = reference_conditional(BAD) / BAD.mean()
    matches(got, want, "lift_matrix(bad)")
    expect.true(np.allclose(got.to_numpy(dtype=float), got.to_numpy(dtype=float).T, rtol=1e-9),
                "`lift_matrix(bad)` should be symmetric.")


@check("Independent events have a lift of 1", category="numerical", concept="prob.independence",
       feedback="When P(b | a) equals P(b), knowing a tells you nothing about b and the lift is exactly 1.")
def independent(s):
    got = frame(s, "lift_matrix", INDEPENDENT, "lift_matrix(independent)")
    expect.close(got.loc["A", "B"], 1.0, kind="closed_form", what='lift_matrix(independent).loc["A", "B"]')


@check("strongest_pair for the Okafor five", concept="prob.independence",
       feedback="Compare the lifts of pairs of different holdings and return the pair with the largest, in column "
       "order, as a tuple.")
def strongest(s):
    got = s.call("strongest_pair", BAD)
    expect.true(isinstance(got, tuple), f"`strongest_pair(bad)` should return a tuple, but it returned {short(got)}.")
    expect.equal(got, ("FEL", "WRH"), what="strongest_pair(bad)")


@check("strongest_pair ranks pairs of different holdings by lift", category="edge", concept="prob.independence",
       feedback="Rank pairs by lift, not by the conditional probability, which depends on which holding comes first. "
       "And leave out the diagonal: 1 / P(a) is large for any rare event and says nothing about two holdings.")
def not_diagonal(s):
    bad = BAD[["VRC", "WRH", "FEL"]]
    lift = reference_conditional(bad) / bad.mean()
    want = max([("VRC", "WRH"), ("VRC", "FEL"), ("WRH", "FEL")], key=lambda p: lift.loc[p[0], p[1]])
    expect.equal(s.call("strongest_pair", bad), want, what='strongest_pair(bad[["VRC", "WRH", "FEL"]])')


@check("bad is not modified", category="quality", concept="ds.pandas_filtering",
       feedback="Select and compute on new objects. Adding a column or filling values in place changes the "
       "caller's frame.")
def unchanged(s):
    s.expect_no_mutation("conditional_matrix", BAD.copy())
    s.expect_no_mutation("lift_matrix", QUIET.copy())
    s.expect_no_mutation("strongest_pair", BAD.copy())
