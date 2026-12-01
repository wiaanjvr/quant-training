import numpy as np
import pandas as pd

from qcheck import check, expect, short

INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
SGBE = _funds[_funds["fund_id"] == "SGBE"].set_index("date")["nav"]


def falls(levels):
    """Independent reference: returns from numpy arrays, compared with zero."""
    x = levels.to_numpy()
    return pd.Series(x[1:] / x[:-1] - 1 < 0, index=levels.index[1:])


EQ, BD = falls(INDEX), falls(SGBE)
N = len(EQ)
N_E, N_B, N_EB = int(EQ.sum()), int(BD.sum()), int((EQ.to_numpy() & BD.to_numpy()).sum())
DAYS = pd.date_range("2026-01-05", periods=4, freq="B")


def event(values):
    return pd.Series(values, index=pd.date_range("2026-02-02", periods=len(values), freq="B"))


@check("daily_falls marks the days the series fell, without the first date", concept="prob.sample_space",
       feedback="A fall is a simple return strictly below zero: an unchanged day is not a fall. The first date has "
       "no previous level, so it has no return and does not belong in the sample space.")
def toy_falls(s):
    levels = pd.Series([100.0, 99.0, 99.0, 101.0, 100.5], index=pd.date_range("2026-01-02", periods=5, freq="B"))
    got = s.call("daily_falls", levels)
    expect.true(isinstance(got, pd.Series), f"`daily_falls(levels)` should return a pandas Series, but it returned {short(got)}.")
    expect.true(list(got.index) == list(levels.index[1:]),
                "`daily_falls(levels)` should be indexed by every date except the first.")
    expect.equal([bool(v) for v in got], [True, False, False, True], what="daily_falls(levels) for 100, 99, 99, 101, 100.5")


@check("The index fell on 398 of 782 days", concept="prob.sample_space",
       feedback="Compute simple daily returns of the index level and count the days below zero, over every date "
       "that has a return.")
def index_falls(s):
    got = s.call("daily_falls", INDEX)
    expect.true(len(got) == N, f"`daily_falls(index_level)` should cover {N} days, but it covers {len(got)}.")
    expect.true(int(got.sum()) == N_E, f"`daily_falls(index_level)` should have {N_E} falls, but it has {int(got.sum())}.")


@check("conditional: among the days on which the condition held", concept="prob.conditional",
       feedback="P(A | B) is the share of B's days on which A also happened: the count of both, divided by the "
       "count of B. Dividing by all days gives P(A and B) instead.")
def toy_conditional(s):
    eq = event([True, True, False, True, True, False])
    bd = event([True, False, False, False, False, True])
    expect.close(s.call("conditional", bd, eq), 0.25, kind="closed_form", what="conditional(bond_fell, equity_fell) on six days")
    expect.close(s.call("conditional", eq, bd), 0.5, kind="closed_form", what="conditional(equity_fell, bond_fell) on six days")


@check("Ingrid's answer, both ways round", concept="prob.conditional",
       feedback="Given that equities fell, the sample space is the 398 equity-down days. Given that bonds fell, it "
       "is the bond-down days. Same intersection, different denominators.")
def ingrid(s):
    expect.close(s.call("conditional", BD, EQ), N_EB / N_E, kind="closed_form", what="conditional(bond_fell, equity_fell)")
    expect.close(s.call("conditional", EQ, BD), N_EB / N_B, kind="closed_form", what="conditional(equity_fell, bond_fell)")


@check("Events are matched by date, not by position", category="edge", concept="prob.conditional",
       feedback="Two Series about the same days may list them in different orders. Combine them with `&`, which "
       "lines them up by their index; converting to arrays first pairs up values by position instead.")
def aligned(s):
    expect.close(s.call("conditional", BD, EQ.iloc[::-1]), N_EB / N_E, kind="closed_form",
                 what="conditional(bond_fell, equity_fell in reverse date order)")


@check("Conditioning on an event that never happened raises ValueError", category="edge", concept="prob.conditional",
       feedback="P(A | B) divides by P(B). If B never happened there is no answer; raise ValueError rather than "
       "returning nan or zero.")
def empty(s):
    expect.raises(ValueError, s.fn("conditional"), event([True, False, True]), event([False, False, False]),
                  what="conditional(a, an event with no True values)")


@check("independence_gap: zero for independent events, and Ingrid's pair", concept="prob.independence",
       feedback="Independence means P(A and B) = P(A) P(B). The gap is the share of days with both, minus the "
       "product of the two shares.")
def gap(s):
    a, b = event([True, True, False, False]), event([True, False, True, False])
    expect.close(s.call("independence_gap", a, b), 0.0, kind="closed_form", what="independence_gap(a, b) for an independent pair")
    expect.close(s.call("independence_gap", BD, EQ), N_EB / N - (N_B / N) * (N_E / N), kind="closed_form",
                 what="independence_gap(bond_fell, equity_fell)")


@check("lift is the conditional over the unconditional, and it is symmetric", category="numerical",
       concept="prob.independence",
       feedback="Lift = P(A | B) / P(A), which equals P(A and B) / (P(A) P(B)), so swapping the two events cannot "
       "change it. If your two orders disagree, check which probability you divide by.")
def lift_check(s):
    expected = (N_EB / N_E) / (N_B / N)
    expect.close(s.call("lift", BD, EQ), expected, kind="closed_form", what="lift(bond_fell, equity_fell)")
    expect.close(s.call("lift", EQ, BD), expected, kind="closed_form", what="lift(equity_fell, bond_fell)")


@check("The multiplication rule links the two conditionals", category="numerical", concept="prob.conditional",
       feedback="P(A | B) P(B) and P(B | A) P(A) are both P(A and B). If they disagree, one of the conditionals "
       "is not dividing by the size of its own condition.")
def multiplication(s):
    gb = s.call("conditional", BD, EQ) * (N_E / N)
    ge = s.call("conditional", EQ, BD) * (N_B / N)
    expect.close(gb, N_EB / N, kind="closed_form", what="conditional(bond_fell, equity_fell) * P(equity fell)")
    expect.close(ge, N_EB / N, kind="closed_form", what="conditional(equity_fell, bond_fell) * P(bond fell)")
