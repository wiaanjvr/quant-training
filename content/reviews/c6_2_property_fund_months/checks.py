import numpy as np

from qcheck import check, expect, short

VALUES = [100.0, 102.4, 104.1, 101.8, 97.6, 95.2, 98.9, 103.0, 104.1, 106.3, 105.0, 104.2]


def reference(values):
    """Positions at the running peak (drawdown exactly 0); episodes are the gaps between them."""
    x = np.array(values, dtype=float)
    dd = x / np.maximum.accumulate(x) - 1
    peaks = list(np.flatnonzero(dd == 0))
    gaps = [b - a for a, b in zip(peaks, peaks[1:]) if b - a > 1]
    if dd[-1] < 0:
        gaps.append(len(x) - 1 - peaks[-1])
    return {"max_drawdown": float(min(dd.min(), 0.0)), "longest": max(gaps, default=0), "under_water": bool(dd[-1] < 0)}


def result(s, values, label):
    got = s.call("under_water", values)
    expect.true(isinstance(got, dict) and {"max_drawdown", "longest", "under_water"} <= set(got),
                f'`under_water({label})` should return a dict with "max_drawdown", "longest" and "under_water"; it returned '
                f"{short(got)}.")
    return got


@check("The fund's deepest fall", concept="risk.max_drawdown",
       feedback="Measure each value against the highest value so far, including the first; the deepest fall is the most "
       "negative value / peak - 1.")
def depth(s):
    expect.close(result(s, VALUES, "values")["max_drawdown"], reference(VALUES)["max_drawdown"], rel=1e-12,
                 what='under_water(values)["max_drawdown"]')


@check("How long it stayed under water, and whether it is under water now", concept="risk.max_drawdown",
       feedback="An episode lasts from its peak's quarter to the first quarter back at or above the peak; 104.1 again counts "
       "as back. The fall at the end is a new episode from the new peak.")
def duration(s):
    got = result(s, VALUES, "values")
    expect.equal(int(got["longest"]), reference(VALUES)["longest"], what='under_water(values)["longest"]')
    expect.equal(bool(got["under_water"]), True, what='under_water(values)["under_water"]')


@check("A fund still falling at the end, and one that never falls", category="edge", concept="risk.max_drawdown",
       feedback="An episode that has not recovered counts to the last quarter; a fund that never falls has 0.0, 0 and False.")
def edges(s):
    falling = [100.0, 101.0, 99.0, 98.0, 97.5, 99.0, 100.5]
    got = result(s, falling, "a fund still below its peak")
    expect.equal(int(got["longest"]), reference(falling)["longest"], what='under_water(a fund still below its peak)["longest"]')
    rising = [100.0, 100.0, 101.0, 103.5]
    got = result(s, rising, "a fund that never falls")
    expect.close(got["max_drawdown"], 0.0, tol=0.0, what='under_water(a fund that never falls)["max_drawdown"]')
    expect.equal(int(got["longest"]), 0, what='under_water(a fund that never falls)["longest"]')
    expect.equal(bool(got["under_water"]), False, what='under_water(a fund that never falls)["under_water"]')
