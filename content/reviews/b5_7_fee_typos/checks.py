import numpy as np
from scipy import optimize, stats

from qcheck import check, expect

FEES = [12.40, 11.95, 13.10, 12.75, 1240.00, 12.20, 11.80, 12.95, 13.40, 12.10,
        12.60, 125.50, 12.85, 12.30, 11.70, 13.05, 12.45, 12.90, 12.15, 12.55]


def huber(x, k=1.345):
    x = np.asarray(x, dtype=float)
    s = 1.4826 * stats.median_abs_deviation(x)
    return optimize.brentq(lambda mu: np.clip((x - mu) / s, -k, k).sum(), x.min() - s, x.max() + s, xtol=1e-14 * s), s


@check("Dev's twenty fees", concept="stat.robust_estimators",
       feedback="Start at the median, weight each fee by min(1, k s / |fee - mu|) with s the MAD, and repeat the weighted "
       "mean until it stops moving.")
def fees(s):
    want, scale = huber(FEES)
    expect.close(s.call("huber_fee", FEES), want, tol=1e-9 * scale, what="huber_fee(fees)")


@check("The typos' size does not matter", concept="stat.breakdown_point",
       feedback="A typo's pull is capped at k scale units however large it is: making it larger should not move the estimate.")
def bigger_typo(s):
    worse = list(FEES)
    worse[4] = 1_240_000.0
    expect.close(s.call("huber_fee", worse), s.call("huber_fee", FEES), tol=1e-9, what="huber_fee(fees with an even larger typo)")


@check("k is respected", category="edge", concept="stat.robust_estimators",
       feedback="With k larger than every scaled distance nothing is capped and the estimate is the mean.")
def large_k(s):
    expect.close(s.call("huber_fee", FEES, k=1e6), float(np.mean(FEES)), rel=1e-9, what="huber_fee(fees, k=1e6)")


@check("A small k approaches the median", category="edge", concept="stat.robust_estimators",
       feedback="As k approaches zero every non-zero residual has the same capped pull, so the Huber estimate approaches the median.")
def small_k(s):
    got = s.call("huber_fee", FEES, k=0.01)
    expect.true(abs(got - np.median(FEES)) < 0.2, f"With k=0.01 the Huber estimate should be near the median, but it is {got}.")


@check("Changing the currency scale is equivariant", concept="stat.robust_estimators",
       feedback="Multiplying and shifting every fee should multiply and shift the estimate by the same amounts.")
def equivariant(s):
    base = s.call("huber_fee", FEES)
    moved = s.call("huber_fee", 2.0 * np.asarray(FEES) + 5.0)
    expect.close(moved, 2.0 * base + 5.0, tol=1e-9, what="huber_fee(2 * fees + 5)")


@check("The result is a float and the fees are unchanged", category="quality", concept="stat.robust_estimators",
       feedback="Return one scalar float and iterate on new weights rather than sorting or overwriting the caller's list.")
def no_mutation(s):
    data = np.asarray(FEES)
    got = s.call("huber_fee", data)
    expect.true(isinstance(got, (float, np.floating)), f"huber_fee(fees) should return a float, but it returned {got}.")
    s.expect_no_mutation("huber_fee", data.copy())


@check("Constant fees have a well-defined estimate", category="edge", concept="stat.robust_estimators",
       feedback="If every fee is identical the MAD is zero and the Huber estimate is that fee.")
def constant(s):
    expect.close(s.call("huber_fee", [12.5] * 8), 12.5, tol=0.0, what="huber_fee([12.5] * 8)")
