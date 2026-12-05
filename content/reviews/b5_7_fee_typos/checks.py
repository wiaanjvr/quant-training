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
