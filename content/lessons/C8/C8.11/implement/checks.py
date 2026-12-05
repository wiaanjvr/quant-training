import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short, walk_forward_splits

TABLE = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date")


def luck_truth(n, t, ppy):
    """Exact mean and sd of the best of n sample Sharpe ratios of t iid normal returns: each is t_(t-1) / sqrt(t)."""
    x = np.linspace(-12, 12, 240001)
    dens = n * stats.t.cdf(x, t - 1) ** (n - 1) * stats.t.pdf(x, t - 1)
    m1, m2 = np.trapezoid(x * dens, x), np.trapezoid(x * x * dens, x)
    scale = math.sqrt(ppy / t)
    return m1 * scale, math.sqrt(m2 - m1 * m1) * scale


def ref_dsr(x, srs):
    x, srs = np.asarray(x, float), np.asarray(srs, float)
    n, t = len(srs), len(x)
    sr = x.mean() / x.std(ddof=1)
    g = 0.5772156649015329
    sr0 = srs.std(ddof=1) * ((1 - g) * stats.norm.isf(1 / n) + g * stats.norm.isf(1 / (n * math.e)))
    m = x - x.mean()
    skew = (m ** 3).mean() / (m ** 2).mean() ** 1.5
    kurt = (m ** 4).mean() / (m ** 2).mean() ** 2
    return sr, sr0, stats.norm.cdf((sr - sr0) * math.sqrt(t - 1) / math.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr * sr))


def ref_wf(table, train, test):
    rows = []
    for tr, te in walk_forward_splits(list(table.index), train, test):
        past = table.loc[tr]
        s = past.mean() / past.std(ddof=1)
        s = s.where(np.isfinite(s))
        k = int(np.nanargmax(s.to_numpy()))
        rows.append(pd.DataFrame({"choice": k, "return": table.loc[te].iloc[:, k].to_numpy()}, index=te))
    return pd.concat(rows)


def same_wf(s, table, train, test, label):
    got = s.call("walk_forward", table, train, test)
    ref = ref_wf(table, train, test)
    expect.true(isinstance(got, pd.DataFrame) and {"choice", "return"} <= set(got.columns),
                f"`walk_forward({label})` should return a DataFrame with the columns choice and return; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`walk_forward({label})` should cover the test months {ref.index[0].date()} to {ref.index[-1].date()} ({len(ref)}); it has {len(got)}.")
    bad = got["choice"].to_numpy(int) != ref["choice"].to_numpy()
    expect.true(not bad.any(), f"`walk_forward({label})` chose a different column in {int(bad.sum())} test month(s), the first "
                f"{ref.index[int(np.argmax(bad))].date() if bad.any() else ''}.")
    expect.true(np.allclose(got["return"].to_numpy(float), ref["return"].to_numpy()), f"`walk_forward({label})['return']` has the wrong values.")


@check("max_sharpe_by_luck: 30 strategies over 33 months", concept="qr.data_snooping",
       feedback="Each trial draws n_periods independent standard normal returns for each of n_strategies, computes each "
       "strategy's Sharpe ratio (mean over sd, ddof=1, times sqrt(periods_per_year)) and keeps the largest; return the "
       "mean of those maxima.")
def luck_30(s):
    truth, sd = luck_truth(30, 33, 12)
    got = s.call("max_sharpe_by_luck", 30, 33, 4000, np.random.default_rng(20261217))
    expect.estimate(got, truth, sd / math.sqrt(4000), what="max_sharpe_by_luck(30, 33, 4000, rng)")


@check("max_sharpe_by_luck: other sizes and daily data", category="edge", concept="qr.backtest_overfitting",
       feedback="Use n_strategies, n_periods and periods_per_year as given: more trials push the best up, a longer history "
       "pulls it down, and daily data annualise with sqrt(252).")
def luck_other(s):
    truth, sd = luck_truth(5, 252, 252)
    got = s.call("max_sharpe_by_luck", 5, 252, 2000, np.random.default_rng(20261218), periods_per_year=252)
    expect.estimate(got, truth, sd / math.sqrt(2000), what="max_sharpe_by_luck(5, 252, 2000, rng, periods_per_year=252)")


@check("The simulation draws only from rng", category="quality", concept="qr.data_snooping",
       feedback="Draw every number from the rng argument: the same seed must give the same answer.")
def reproducible(s):
    s.expect_reproducible("max_sharpe_by_luck", 10, 24, 300)
    expect.true(not s.uses_global_random(within="max_sharpe_by_luck"), "`max_sharpe_by_luck` draws from numpy's global random state; use `rng`.")


@check("deflated_sharpe: the best of the thirty over 65 months", concept="qr.backtest_overfitting",
       feedback="sr = mean / sd (ddof=1) of the best's returns; SR0 = sd (ddof=1) of the trials' Sharpe ratios x ((1 - "
       "gamma) z(1 - 1/N) + gamma z(1 - 1/(N e))); DSR = Phi((sr - SR0) sqrt(T - 1) / sqrt(1 - skew sr + (kurt - 1)/4 "
       "sr^2)) with scipy's default (biased) skew and Pearson kurtosis.")
def dsr_founders(s):
    monthly = TABLE.mean() / TABLE.std(ddof=1)
    best = monthly.idxmax()
    sr, sr0, dsr = ref_dsr(TABLE[best], monthly)
    got = s.call("deflated_sharpe", TABLE[best].to_numpy(), monthly.to_numpy())
    expect.true(isinstance(got, dict), f"`deflated_sharpe(...)` should return a dict; it returned {short(got)}.")
    expect.close(got["sr"], sr, kind="numerical", what='deflated_sharpe(best, sharpes)["sr"]')
    expect.close(got["sr0"], sr0, kind="numerical", what='deflated_sharpe(best, sharpes)["sr0"]')
    expect.close(got["dsr"], dsr, kind="numerical", what='deflated_sharpe(best, sharpes)["dsr"]')


@check("deflated_sharpe on skewed, fat-tailed returns", category="edge", concept="qr.backtest_overfitting",
       feedback="Skewness and kurtosis enter the denominator: use the selected strategy's own, kurtosis not in excess.")
def dsr_tails(s):
    rng = np.random.default_rng(20261219)
    x = 0.01 + 0.03 * rng.standard_t(4, 120) + 0.02 * rng.exponential(1, 120)
    srs = rng.normal(0.05, 0.1, 50)
    sr, sr0, dsr = ref_dsr(x, srs)
    got = s.call("deflated_sharpe", list(x), list(srs))
    expect.close(got["dsr"], dsr, kind="numerical", what='deflated_sharpe(skewed_returns, fifty_sharpes)["dsr"]')


@check("walk_forward: choose on the past, hold the next six months", concept="qr.walk_forward",
       feedback="Windows as walk_forward_splits makes them: train on rows [s, s + train), test on the next test rows, s = "
       "0, test, 2 test, ... while a full test window fits; choose the column with the highest train Sharpe (the first on a "
       "tie) and keep its test returns.")
def wf(s):
    same_wf(s, TABLE, 24, 6, "variations, 24, 6")


@check("No look-ahead in the walk-forward choice", concept="qr.out_of_sample_discipline",
       feedback="The auditor cuts the table at several months: a month's chosen column may depend only on months before it.")
def auditor(s):
    s.expect_no_lookahead("walk_forward", TABLE.copy(), 24, 1)


@check("A column with no variation in a window", category="edge", concept="qr.walk_forward",
       feedback="A column whose training returns never vary has no Sharpe ratio: skip it, never choose it.")
def flat_column(s):
    t = TABLE.iloc[:, :5].copy()
    t.iloc[:30, 0] = 0.0
    t.iloc[:, 3] = t.iloc[:, 4]  # a tie: the first of equal columns wins
    same_wf(s, t, 12, 3, "five_columns_one_flat, 12, 3")


@check("Nothing passed in is changed", category="quality", concept="qr.walk_forward",
       feedback="Read the table; never sort or fill it in place.")
def no_mutation(s):
    s.expect_no_mutation("walk_forward", TABLE.copy(), 24, 6)
