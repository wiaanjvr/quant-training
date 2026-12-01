import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_f = pd.read_csv("fund_prices.csv", parse_dates=["date"])
HAEF = _f[_f["fund_id"] == "HAEF"].set_index("date")["nav"].pct_change().dropna().to_numpy()
KEYS = {"observed", "median", "low", "high", "share_beyond_30"}
# Means over 200 independent runs of 5,000 resamples at level 0.90 (the author's reference), and the standard
# deviation of a single run's figure: the standard error a correct implementation is judged by.
TRUTH = {1: {"median": (-0.26550, 0.00176), "low": (-0.46151, 0.00368), "high": (-0.15199, 0.00134), "share_beyond_30": (0.36926, 0.00678)},
         21: {"median": (-0.28094, 0.00183), "low": (-0.49160, 0.00422), "high": (-0.16235, 0.00186), "share_beyond_30": (0.43038, 0.00669)}}


def worst_loop(returns):
    """Day by day, one path at a time."""
    out = []
    for row in np.asarray(returns, dtype=float):
        value, peak, worst = 1.0, 1.0, 0.0
        for r in row:
            value *= 1 + r
            peak = max(peak, value)
            worst = min(worst, value / peak - 1)
        out.append(worst)
    return np.array(out)


def drawdowns(s, returns, label):
    got = s.call("max_drawdowns", returns)
    arr = np.asarray(got, dtype=float) if isinstance(got, (list, np.ndarray)) else None
    expect.true(arr is not None and arr.shape == (np.asarray(returns).shape[0],),
                f"`max_drawdowns({label})` should return one value per row, but it returned {short(got)}.")
    return arr


def ranged(s, block, seed, level=0.90):
    got = s.call("drawdown_range", HAEF, block, 5_000, level, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, dict) and set(got) == KEYS,
                f"`drawdown_range(halberd, {block}, 5000, {level}, rng)` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    return got


@check("max_drawdowns agrees with a day-by-day calculation", concept="fin.drawdown",
       feedback="Each row is a path starting at 1: multiply up the returns, track the highest value so far, and take the "
       "most negative ratio of value to peak, less one.")
def paths(s):
    returns = np.random.default_rng(20261301).normal(0.0003, 0.015, (40, 250))
    got = drawdowns(s, returns, "40 simulated paths")
    for i, (a, b) in enumerate(zip(got, worst_loop(returns))):
        expect.close(a, b, kind="closed_form", what=f"max_drawdowns(40 simulated paths)[{i}]")


@check("The start counts as a peak; a path that never falls has none", category="edge", concept="fin.drawdown",
       feedback="The value is 1 before the first return, so a first-day loss of 10% is a drawdown of -0.10, and a path "
       "that only rises has a worst drawdown of 0, not a positive number.")
def edges(s):
    returns = np.array([[-0.10, 0.05, 0.02], [0.01, 0.02, 0.03], [0.10, -0.20, 0.30]])
    got = drawdowns(s, returns, "three short paths")
    for i, want in enumerate(worst_loop(returns)):
        expect.close(got[i], want, kind="closed_form", what=f"max_drawdowns(three short paths)[{i}]")


@check("Eight thousand paths at once", category="efficiency", concept="ds.numpy_vectorisation",
       feedback="Compute every row together with `np.cumprod` and `np.maximum.accumulate` along axis 1; a Python loop over "
       "days and paths is hundreds of times slower.")
def fast(s):
    returns = np.random.default_rng(20261302).normal(0.0003, 0.015, (8_000, 782))
    seconds = s.seconds("max_drawdowns", returns, repeat=2)
    expect.true(seconds < 0.4, f"`max_drawdowns` took {seconds:.2f} s for 8,000 paths of 782 days; a vectorised version takes about 0.05 s.")


@check("Halberd's observed worst drawdown", concept="fin.drawdown",
       feedback="The observed figure is the worst drawdown of the 782 returns themselves, in their own order.")
def observed(s):
    got = ranged(s, 1, 20261303)
    expect.close(got["observed"], worst_loop(HAEF[None, :])[0], kind="closed_form", what='drawdown_range(...)["observed"]')


def against_truth(s, block, seed):
    got = ranged(s, block, seed)
    for key, (truth, sd) in TRUTH[block].items():
        expect.estimate(got[key], truth, sd * 1.01, what=f'drawdown_range(halberd, {block}, 5000, 0.9, rng)["{key}"]')


@check("Single days: the median, the 90% range and the share beyond -30%", category="numerical", concept="stat.bootstrap_ci",
       feedback="With a block of 1, each resample draws 782 single days with replacement. The median of the 5,000 worst "
       "drawdowns is about -0.265, and their 5% and 95% quantiles about -0.46 and -0.15.")
def single_days(s):
    against_truth(s, 1, 20261304)


@check("Blocks of 21 days keep the bad weeks together", category="numerical", concept="stat.block_bootstrap",
       feedback="Circular blocks of 21 consecutive days, wrapping round the end: the median deepens to about -0.28 and the "
       "share at or below -30% rises to about 43%.")
def blocks(s):
    against_truth(s, 21, 20261305)


@check("Reproducible from rng; level is used", concept="se.reproducibility",
       feedback="Draw only from the `rng` passed in. The same seed must give the same figures, and a narrower `level` a "
       "narrower range around the same median.")
def reproducible(s):
    a, b = ranged(s, 21, 20261306), ranged(s, 21, 20261306)
    expect.true(all(a[k] == b[k] for k in KEYS), "`drawdown_range` gave different figures for the same seed.")
    expect.true(not s.uses_global_random(), "Your code draws from global random state somewhere instead of from `rng`.")
    half = ranged(s, 21, 20261306, level=0.5)
    expect.true(half["median"] == a["median"] and a["low"] < half["low"] < half["high"] < a["high"],
                "With the same seed, `level` 0.5 should give a range inside the 0.9 one, around the same median.")


@check("Nothing passed in is changed", category="quality", concept="stat.bootstrap",
       feedback="Index into a copy or a new array; never compound the caller's returns in place.")
def no_mutation(s):
    s.expect_no_mutation("max_drawdowns", np.random.default_rng(1).normal(0, 0.01, (5, 30)))
    x = HAEF.copy()
    s.fn("drawdown_range")(x, 5, 200, 0.9, np.random.default_rng(2))
    expect.true(np.array_equal(x, HAEF), "`drawdown_range` changed the returns it was given.")
