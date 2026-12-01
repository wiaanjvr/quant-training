import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_f = pd.read_csv("fund_prices.csv", parse_dates=["date"])
HAEF = _f[_f["fund_id"] == "HAEF"].set_index("date")["nav"].pct_change().dropna().to_numpy()
MEAN = lambda a: np.asarray(a).mean(axis=1)  # noqa: E731
SAMPLE = np.random.default_rng(20261295).standard_t(4, 150) * 0.01


def values(s, name, args, n_boot, label):
    got = s.call(name, *args)
    arr = np.asarray(got, dtype=float) if isinstance(got, (list, np.ndarray)) else None
    expect.true(arr is not None and arr.shape == (n_boot,),
                f"`{name}({label})` should return an array of {n_boot} values, one per resample, but it returned {short(got)}.")
    return arr


@check("bootstrap: reproducible from rng, and nothing global", concept="se.reproducibility",
       feedback="Draw every position from the `rng` you are given, never from `np.random.<function>` or the `random` "
       "module: the same seed must give the same values, and another seed different ones.")
def boot_reproducible(s):
    s.expect_reproducible("bootstrap", SAMPLE, MEAN, 200)
    expect.true(not s.uses_global_random(within="bootstrap"), "`bootstrap` draws from global random state instead of `rng`.")


@check("bootstrap: the standard error of a mean matches the formula", category="numerical", concept="stat.bootstrap",
       feedback="Each resample must be n values drawn with replacement from x, all n of them. Its mean then varies with "
       "standard deviation sigma / sqrt(n), sigma computed with n in the denominator.")
def boot_mean_se(s):
    n_boot = 4_000
    got = values(s, "bootstrap", (SAMPLE, MEAN, n_boot, np.random.default_rng(20261296)), n_boot, "sample, mean, 4000, rng")
    theory = SAMPLE.std() / math.sqrt(len(SAMPLE))
    expect.estimate(got.std(), theory, theory / math.sqrt(2 * n_boot), what="bootstrap(...).std()")
    expect.estimate(got.mean(), SAMPLE.mean(), theory / math.sqrt(n_boot), what="bootstrap(...).mean()")


@check("bootstrap: resamples are made of the data's own values", category="edge", concept="stat.bootstrap",
       feedback="A resample draws positions in x, so every value in it is one of x's values; it never invents new ones "
       "or draws from a fitted distribution.")
def boot_values(s):
    x = np.array([0.012, -0.031, 0.007, 0.044, -0.018])
    top = values(s, "bootstrap", (x, lambda a: np.asarray(a).max(axis=1), 500, np.random.default_rng(20261297)), 500, "five returns, row maximum, 500, rng")
    expect.true(np.isin(top, x).all(), "Some resampled maxima are not values of x.")
    expect.true(len(np.unique(top)) >= 3, "The resampled maxima barely vary: are the resamples drawn with replacement?")


@check("block_bootstrap: reproducible from rng, and nothing global", concept="se.reproducibility",
       feedback="Draw the block starts from the `rng` you are given and nothing else.")
def block_reproducible(s):
    s.expect_reproducible("block_bootstrap", SAMPLE, MEAN, 10, 200)
    expect.true(not s.uses_global_random(within="block_bootstrap"), "`block_bootstrap` draws from global random state instead of `rng`.")


@check("block_bootstrap: runs of consecutive values survive", concept="stat.block_bootstrap",
       feedback="Each resample joins ceil(n / block) blocks; inside a block, each value is followed by the next value of "
       "x, wrapping from the last to the first. With x = 0, 1, ..., n - 1, almost every step in a resample is +1 mod n.")
def block_runs(s):
    n, block, n_boot = 10, 3, 400
    x = np.arange(n, dtype=float)
    def steps(a):
        a = np.asarray(a)
        return ((a[:, 1:] - a[:, :-1]) % n == 1).sum(axis=1).astype(float)
    got = values(s, "block_bootstrap", (x, steps, block, n_boot, np.random.default_rng(20261298)), n_boot, "0..9, consecutive steps, 3, 400, rng")
    expect.true(got.min() >= n - math.ceil(n / block),
                f"Some resamples of 0..9 with blocks of 3 have only {int(got.min())} consecutive steps out of 9; four blocks "
                "should leave at least 6.")
    shapes = values(s, "block_bootstrap", (x, lambda a: np.full(np.asarray(a).shape[0], np.asarray(a).shape[1], dtype=float), block, 50, np.random.default_rng(1)), 50, "row length")
    expect.true((shapes == n).all(), "Each block resample should be cut to exactly n values.")


@check("block_bootstrap: a block as long as the data is a rotation", category="edge", concept="stat.block_bootstrap",
       feedback="With block equal to n, each resample is one block that starts somewhere and wraps round: a rotation of "
       "x. Wrap with the modulo, rather than stopping at the end or shifting the start.")
def block_rotation(s):
    x = np.array([0.03, -0.01, 0.02, -0.04, 0.05, 0.00, -0.02])
    def circular_lag_sum(a):
        a = np.asarray(a)
        return (a * np.roll(a, 1, axis=1)).sum(axis=1)
    got = values(s, "block_bootstrap", (x, circular_lag_sum, len(x), 300, np.random.default_rng(20261299)), 300, "seven returns, block 7")
    expect.true(np.allclose(got, (x * np.roll(x, 1)).sum()), "With block = n, some resamples are not rotations of x.")


@check("percentile_interval", concept="stat.bootstrap_ci",
       feedback="Take the (1 - level) / 2 and (1 + level) / 2 quantiles of the values with `np.quantile`, in that order.")
def percentile(s):
    v = np.random.default_rng(20261300).lognormal(0, 0.5, 999)
    for level in (0.95, 0.90):
        got = s.call("percentile_interval", v, level)
        want = np.quantile(v, [(1 - level) / 2, (1 + level) / 2])
        expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`percentile_interval(values, {level})` should return (low, high), but it returned {short(got)}.")
        expect.close(got[0], want[0], kind="closed_form", what=f"percentile_interval(values, {level})[0]")
        expect.close(got[1], want[1], kind="closed_form", what=f"percentile_interval(values, {level})[1]")
    got = s.call("percentile_interval", v)
    expect.close(got[0], np.quantile(v, 0.025), kind="closed_form", what="percentile_interval(values)[0]")


@check("Halberd's mean, and nothing changed", category="quality", concept="ds.numpy_vectorisation",
       feedback="On 782 returns and 5,000 resamples the bootstrap standard error of the mean is about 0.00040. Keep "
       "the work in one indexed array, and leave x as it was.")
def halberd(s):
    got = values(s, "bootstrap", (HAEF, MEAN, 5_000, np.random.default_rng(20261201)), 5_000, "halberd, mean, 5000, rng")
    theory = HAEF.std() / math.sqrt(len(HAEF))
    expect.estimate(got.std(), theory, theory / math.sqrt(10_000), what="bootstrap(halberd, mean, 5000, rng).std()")
    for name, extra in (("bootstrap", ()), ("block_bootstrap", (21,))):
        x = HAEF.copy()
        s.fn(name)(x, MEAN, *extra, 100, np.random.default_rng(3))
        expect.true(np.array_equal(x, HAEF), f"`{name}` changed the returns it was given.")
