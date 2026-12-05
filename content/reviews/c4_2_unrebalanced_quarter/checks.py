import numpy as np
import pandas as pd

from qcheck import check, expect, short

NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
W = pd.Series({"MWEF": 0.60, "SGBE": 0.40})
START, END = pd.Timestamp("2026-06-30"), pd.Timestamp("2026-09-30")


def daily_reference(weights, start, end):
    """Day by day: weights drift with each day's returns, and the money gained is added up."""
    r = NAV[list(weights.index)].pct_change().loc[start:end].iloc[1:]
    w, growth, contrib = weights.to_numpy(dtype=float), 1.0, np.zeros(len(weights))
    for row in r.to_numpy():
        rp = w @ row
        contrib += growth * w * row
        growth *= 1 + rp
        w = w * (1 + row) / (1 + rp)
    return growth - 1, w, contrib


def result(s, weights, start, end, label):
    got = s.call("quarter_drift", NAV, weights, start, end)
    expect.true(isinstance(got, dict) and {"return", "weights", "contributions"} <= set(got),
                f"`quarter_drift({label})` should return a dict with 'return', 'weights' and 'contributions', but it "
                f"returned {short(got)}.")
    return got


@check("The Thackeray quarter", concept="port.weight_drift",
       feedback="Each fund's money grows by its own return; the end weights are each fund's money over the total.")
def thackeray(s):
    got = result(s, W, START, END, "nav, weights, start, end")
    total, w, contrib = daily_reference(W, START, END)
    expect.close(got["return"], total, kind="closed_form", what="quarter_drift(...)['return']")
    expect.seq_close(pd.Series(got["weights"]).reindex(W.index).to_numpy(), list(w), tol=1e-12, what="quarter_drift(...)['weights']")
    expect.seq_close(pd.Series(got["contributions"]).reindex(W.index).to_numpy(), list(contrib), tol=1e-12,
                     what="quarter_drift(...)['contributions']")


@check("Three funds over a different period", concept="port.contribution",
       feedback="The same arithmetic for any funds and dates: contributions add up to the return, weights to one.")
def three_funds(s):
    w = pd.Series({"KGLD": 0.2, "MWEI": 0.5, "SGBE": 0.3})
    a, b = pd.Timestamp("2024-01-31"), pd.Timestamp("2024-07-31")
    got = result(s, w, a, b, "nav, three_weights, 2024-01-31, 2024-07-31")
    total, wt, contrib = daily_reference(w, a, b)
    expect.close(got["return"], total, kind="closed_form", what="quarter_drift(three funds)['return']")
    expect.close(float(pd.Series(got["contributions"]).sum()), total, kind="closed_form", what="sum of the contributions")
    expect.close(float(pd.Series(got["weights"]).sum()), 1.0, kind="closed_form", what="sum of the end weights")


@check("The weights passed in are not changed", category="quality", concept="port.weight_drift",
       feedback="Compute the end weights as a new Series; never write into the one you were given.")
def no_mutation(s):
    s.expect_no_mutation("quarter_drift", NAV, W.copy(), START, END)
