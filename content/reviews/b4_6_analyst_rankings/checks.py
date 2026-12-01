import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short

A = [7, 4, 9, 6, 6, 3, 8, 5, 7, 2, 9, 4]
B = [68, 52, 81, 49, 70, 30, 77, 58, 61, 35, 74, 40]


def ranks(x):
    """Average ranks, from 1, written out."""
    order = sorted(range(len(x)), key=lambda i: x[i])
    out = [0.0] * len(x)
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def reference(a, b, level):
    r = float(np.corrcoef(ranks(a), ranks(b))[0, 1])
    half = stats.norm.ppf(1 - (1 - level) / 2) / math.sqrt(len(a) - 3)
    return r, math.tanh(math.atanh(r) - half), math.tanh(math.atanh(r) + half)


def result(s, a, b, level, label):
    got = s.call("agreement", a, b, level)
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`agreement({label})` should return (r, low, high), but it returned {short(got)}.")
    return got


@check("The two analysts at 95%", concept="stat.pearson_spearman",
       feedback="Rank each analyst's scores, giving tied scores the average of their ranks, and correlate the ranks.")
def analysts(s):
    got, ref = result(s, A, B, 0.95, "a, b, 0.95"), reference(A, B, 0.95)
    expect.close(got[0], ref[0], kind="closed_form", what="agreement(a, b)[0]")


@check("The Fisher interval", concept="stat.correlation_inference",
       feedback="Transform with artanh, add and subtract the normal quantile over sqrt(n - 3), with n the number of "
       "companies, and transform back with tanh.")
def interval(s):
    for level in (0.95, 0.90):
        got, ref = result(s, A, B, level, f"a, b, {level}"), reference(A, B, level)
        expect.close(got[1], ref[1], kind="numerical", what=f"agreement(a, b, {level})[1]")
        expect.close(got[2], ref[2], kind="numerical", what=f"agreement(a, b, {level})[2]")


@check("Opposite views give a negative correlation", category="edge", concept="stat.pearson_spearman",
       feedback="If one analyst ranks the companies in exactly the reverse order, Spearman's correlation is -1 less a "
       "touch for ties; the scales still do not matter.")
def reversed_views(s):
    flipped = [10 - v for v in A]
    got, ref = result(s, flipped, B, 0.95, "10 - a, b, 0.95"), reference(flipped, B, 0.95)
    expect.close(got[0], ref[0], kind="closed_form", what="agreement(10 - a, b)[0]")
