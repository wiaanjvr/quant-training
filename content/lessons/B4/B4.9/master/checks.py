import math

import numpy as np
import pandas as pd
from scipy import signal

from qcheck import check, expect, short

_navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_lv = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_pair = pd.concat([_navs["HAEF"].pct_change(), _lv.pct_change()], axis=1).dropna()
FUND, MARKET = _pair.iloc[:, 0].to_numpy(), _pair.iloc[:, 1].to_numpy()
FIELDS = {"observed_difference": "number", "low": "number", "high": "number", "worse_than_index": "bool", "caveat": "text"}
MEAN_GAP = lambda A, B: np.asarray(A).mean(axis=1) - np.asarray(B).mean(axis=1)  # noqa: E731
SIMS, N, PHI, RHO, BLOCK, BOOTS = 300, 250, 0.5, 0.9, 20, 500


def worst(returns):
    values = np.concatenate([np.ones((returns.shape[0], 1)), np.cumprod(1 + returns, axis=1)], axis=1)
    return (values / np.maximum.accumulate(values, axis=1) - 1).min(axis=1)


def ar_matrix(rng, trials, n, phi, burn=100):
    z = rng.normal(size=(trials, n + burn))
    return signal.lfilter([1.0], [1.0, -phi], z, axis=1)[:, burn:] * math.sqrt(1 - phi**2)


def simulated_pairs(seed):
    """Pairs whose true mean difference is 0: a common AR(1) driver, b mostly the driver, a little of its own."""
    rng = np.random.default_rng(seed)
    common, own = ar_matrix(rng, SIMS, N, PHI), ar_matrix(rng, SIMS, N, PHI)
    return 0.01 * common, 0.01 * (RHO * common + math.sqrt(1 - RHO**2) * own)


TRUE_SD = 0.01 * math.sqrt(((1 - RHO) ** 2 + (1 - RHO**2)) * (1 + PHI) / (1 - PHI) / N)


def interval(s, a, b, statistic, block, n_boot, level, rng, label):
    got = s.call("paired_interval", a, b, statistic, block, n_boot, level, rng=rng)
    ok = isinstance(got, (tuple, list)) and len(got) == 2 and all(isinstance(v, (int, float, np.floating)) for v in got)
    expect.true(ok, f"`paired_interval({label})` should return (low, high), but it returned {short(got)}.")
    return float(got[0]), float(got[1])


def coverage_and_width(s, seed):
    a, b = simulated_pairs(seed)
    fn = s.fn("paired_interval")
    rng = np.random.default_rng(seed + 1)
    covered, widths = 0, []
    for k in range(SIMS):
        try:
            low, high = fn(a[k], b[k], MEAN_GAP, BLOCK, BOOTS, 0.95, rng)
        except Exception as exc:  # noqa: BLE001
            expect.true(False, f"`paired_interval` raised {type(exc).__name__} on a simulated pair: {exc}")
        covered += low <= 0.0 <= high
        widths.append(high - low)
    return covered / SIMS, float(np.median(widths)) / (2 * 1.96 * TRUE_SD)


@check("Reproducible from rng, and nothing global", concept="se.reproducibility",
       feedback="Draw every resample from the `rng` you are given: the same seed must give the same interval, and another "
       "seed a different one.")
def reproducible(s):
    one = interval(s, FUND, MARKET, MEAN_GAP, 21, 300, 0.9, np.random.default_rng(20261311), "halberd, index, mean gap, 21, 300, 0.9, rng")
    two = interval(s, FUND, MARKET, MEAN_GAP, 21, 300, 0.9, np.random.default_rng(20261311), "the same, same seed")
    three = interval(s, FUND, MARKET, MEAN_GAP, 21, 300, 0.9, np.random.default_rng(20261312), "the same, another seed")
    expect.true(one == two and one != three, "The same seed should reproduce the interval exactly and another seed should change it.")
    expect.true(not s.uses_global_random(), "Your code draws from global random state somewhere instead of from `rng`.")


@check("Identical series differ by nothing", category="edge", concept="stat.bootstrap",
       feedback="When `a` and `b` are the same series, every resampled pair is identical, so a difference of means is 0 "
       "in every resample and the interval is (0, 0). Resample the two series on the same days.")
def identical(s):
    low, high = interval(s, FUND, FUND.copy(), MEAN_GAP, 21, 300, 0.9, np.random.default_rng(20261313), "halberd, halberd, ...")
    expect.true(abs(low) < 1e-15 and abs(high) < 1e-15, f"`paired_interval(halberd, halberd, mean gap, ...)` gave ({low:.3g}, {high:.3g}), not (0, 0).")


@check("FINDINGS: Halberd against the index", concept="stat.bootstrap_ci",
       feedback="The observed difference is Halberd's worst drawdown minus the index's, on the 782 shared days. The "
       "interval must be your function's with block 21, 5,000 resamples, level 0.90 and default_rng(20261201); a "
       "percentile interval runs from about -0.076 to +0.007.")
def findings(s):
    found = s.findings(FIELDS)
    observed = worst(FUND[None, :])[0] - worst(MARKET[None, :])[0]
    expect.close(found["observed_difference"], observed, kind="closed_form", what='FINDINGS["observed_difference"]')
    gap = lambda A, B: worst(np.asarray(A)) - worst(np.asarray(B))  # noqa: E731
    low, high = interval(s, FUND, MARKET, gap, 21, 5_000, 0.90, np.random.default_rng(20261201), "halberd, index, drawdown gap, 21, 5000, 0.9, default_rng(20261201)")
    expect.close(found["low"], low, tol=1e-9, what='FINDINGS["low"] (your function, as specified)')
    expect.close(found["high"], high, tol=1e-9, what='FINDINGS["high"] (your function, as specified)')
    expect.true(-0.10 <= low <= -0.045 and -0.01 <= high <= 0.04,
                f"Your interval ({low:.3f}, {high:.3f}) is far from what paired 21-day blocks give, about (-0.076, 0.007).")


@check("The conclusion follows from the interval", concept="stat.bootstrap_ci",
       feedback="Halberd's drawdown is shown to be deeper only if the whole interval for the difference lies below zero.")
def conclusion(s):
    found = s.findings(FIELDS)
    shows = found["high"] < 0
    expect.true(bool(found["worse_than_index"]) == bool(shows),
                f'`FINDINGS["worse_than_index"]` is {found["worse_than_index"]}, but your interval ({found["low"]:.3f}, {found["high"]:.3f}) says otherwise.')


@check("Nothing passed in is changed", category="quality", concept="stat.bootstrap",
       feedback="Index into the inputs to build resamples; never shuffle or sort the caller's arrays in place.")
def no_mutation(s):
    a, b = FUND.copy(), MARKET.copy()
    s.fn("paired_interval")(a, b, MEAN_GAP, 21, 100, 0.9, np.random.default_rng(4))
    expect.true(np.array_equal(a, FUND) and np.array_equal(b, MARKET), "`paired_interval` changed the returns it was given.")


@check("Hidden check", hidden=True, category="numerical", concept="stat.block_bootstrap",
       feedback="A hidden case simulates hundreds of pairs of series whose true difference in means is known, with days "
       "related to their neighbours. Your 95% intervals missed the truth far more often than one time in twenty: "
       "resampling single days, or blocks shorter than `block`, treats related days as independent and makes the "
       "interval too narrow.")
def coverage(s):
    rate, _ = coverage_and_width(s, 20261314)
    expect.true(rate >= 0.86, f"The 95% intervals covered the true difference in only {rate:.0%} of {SIMS} simulated pairs.")


@check("Hidden check", hidden=True, category="numerical", concept="stat.bootstrap",
       feedback="A hidden case simulates pairs of closely related series. Your intervals were several times wider than the "
       "true uncertainty of the difference: resampling the two series separately breaks each day's pair and treats "
       "series that move together as unrelated.")
def width(s):
    _, ratio = coverage_and_width(s, 20261315)
    expect.true(ratio <= 1.5, f"The intervals' median width was {ratio:.1f} times the true 95% width.")


@check("Hidden check", hidden=True, category="correctness", concept="stat.bootstrap",
       feedback="A hidden case asks for an interval for the correlation between the two series. Your resamples did not keep "
       "each day's two returns together, so the relationship between the series disappeared from them.")
def keeps_pairs(s):
    corr = lambda A, B: np.array([np.corrcoef(x, y)[0, 1] for x, y in zip(np.asarray(A), np.asarray(B))])  # noqa: E731
    low, high = interval(s, FUND, MARKET, corr, 21, 200, 0.9, np.random.default_rng(20261316), "halberd, index, correlation, 21, 200, 0.9, rng")
    observed = np.corrcoef(FUND, MARKET)[0, 1]
    expect.true(low > 0.9 and low <= observed <= high + 1e-9, f"The interval for the correlation, ({low:.3f}, {high:.3f}), does not sit around the observed {observed:.3f}.")
