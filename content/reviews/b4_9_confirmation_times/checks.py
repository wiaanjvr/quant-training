import numpy as np
from scipy import stats

from qcheck import check, expect, short

TRADES = [14, 9, 22, 11, 38, 16, 12, 95, 19, 13, 27, 10, 17, 44, 15, 21, 12, 31, 18, 64, 11, 26, 14, 20, 16]


def exact_quantile(x, q):
    """The exact bootstrap distribution of the median of an odd-sized sample: P(median <= v) is the chance that more
    than half of n draws are at most v, a binomial tail."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    for v in np.unique(x):
        if stats.binom.sf(n // 2, n, (x <= v).mean()) >= q:
            return v
    return x.max()


def result(s, x, n_boot, level, seed, label):
    got = s.call("median_interval", x, n_boot, level, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`median_interval({label})` should return (median, low, high), but it returned {short(got)}.")
    return got


@check("The median, reproducibly", concept="stat.bootstrap",
       feedback="Return the sample's own median first; draw the resamples only from `rng`, so that one seed always gives "
       "the same interval.")
def median(s):
    got = result(s, TRADES, 5_000, 0.95, 20261201, "trades, 5000, 0.95, default_rng(20261201)")
    expect.close(got[0], 17.0, kind="closed_form", what="median_interval(...)[0]")
    again = result(s, TRADES, 5_000, 0.95, 20261201, "the same, same seed")
    expect.true(tuple(got) == tuple(again), "The same seed gave a different interval.")
    expect.true(not s.uses_global_random(within="median_interval"), "`median_interval` draws from global random state instead of `rng`.")


@check("The 95% interval for the 25 trades", category="numerical", concept="stat.bootstrap_ci",
       feedback="Resample all 25 times with replacement 5,000 times, take each resample's median, and the 2.5% and 97.5% "
       "quantiles of those medians: about 14 and 22 minutes.")
def trades_interval(s):
    got = result(s, TRADES, 5_000, 0.95, 20261317, "trades, 5000, 0.95, rng")
    lo_band = (exact_quantile(TRADES, 0.015), exact_quantile(TRADES, 0.035))
    hi_band = (exact_quantile(TRADES, 0.965), exact_quantile(TRADES, 0.985))
    expect.true(lo_band[0] <= got[1] <= lo_band[1] and hi_band[0] <= got[2] <= hi_band[1],
                f"`median_interval(trades, 5000, 0.95, rng)` gave ({got[1]}, {got[2]}); the bootstrap interval is about ({lo_band[1]:g}, {hi_band[1]:g}).")


@check("Another custodian, another level", category="edge", concept="stat.bootstrap_ci",
       feedback="Use the times and the level you are given: a 90% interval takes the 5% and 95% quantiles, and a 50% "
       "interval the 25% and 75%, half of 1 - level in each tail.")
def other(s):
    half = result(s, TRADES, 5_000, 0.50, 20261319, "trades, 5000, 0.50, rng")
    expect.true(exact_quantile(TRADES, 0.22) <= half[1] <= exact_quantile(TRADES, 0.28) and exact_quantile(TRADES, 0.72) <= half[2] <= exact_quantile(TRADES, 0.78),
                f"`median_interval(trades, 5000, 0.50, rng)` gave ({half[1]}, {half[2]}), not the 25% and 75% quantiles of the resampled medians.")
    x = [8, 12, 7, 30, 9, 11, 10, 14, 6, 13, 9, 22, 10, 8, 12]
    got = result(s, x, 5_000, 0.90, 20261318, "fifteen other trades, 5000, 0.90, rng")
    expect.close(got[0], float(np.median(x)), kind="closed_form", what="median_interval(fifteen other trades, ...)[0]")
    expect.true(exact_quantile(x, 0.035) <= got[1] <= exact_quantile(x, 0.065) and exact_quantile(x, 0.935) <= got[2] <= exact_quantile(x, 0.965),
                f"`median_interval(fifteen other trades, 5000, 0.90, rng)` gave ({got[1]}, {got[2]}), not the 5% and 95% quantiles of the resampled medians.")
