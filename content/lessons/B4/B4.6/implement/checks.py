import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
STC = _p[_p["ticker"] == "STC"].set_index("date")["close"]
_c = pd.read_csv("commodities.csv", parse_dates=["date"])
BRENT = _c[_c["commodity"] == "brent"].set_index("date")["price_usd"]
STC_R, BRENT_R = STC.pct_change().dropna(), BRENT.pct_change().dropna()
X = [0.012, -0.004, 0.021, 0.003, -0.015, 0.009, 0.017, -0.002, 0.006, -0.011]
Y = [0.008, -0.010, 0.015, 0.006, -0.004, 0.002, 0.020, -0.009, 0.001, -0.003]


def fisher(r, n, level):
    z = math.atanh(r)
    half = stats.norm.ppf(1 - (1 - level) / 2) / math.sqrt(n - 3)
    return math.tanh(z - half), math.tanh(z + half)


@check("pearson agrees with scipy", concept="stat.pearson_spearman",
       feedback="Subtract each series' mean, multiply the deviations pair by pair and add them up, then divide by the "
       "square root of the product of the two sums of squared deviations.")
def pearson_basic(s):
    expect.close(s.call("pearson", X, Y), stats.pearsonr(X, Y).statistic, kind="closed_form", what="pearson(x, y)")
    expect.close(s.call("pearson", STC_R, BRENT_R), stats.pearsonr(STC_R, BRENT_R).statistic, kind="closed_form",
                 what="pearson(stc_returns, brent_returns)")


@check("Units and direction", category="edge", concept="stat.pearson_spearman",
       feedback="A correlation has no units: rescaling or shifting a series leaves it unchanged, and turning one series "
       "upside down flips its sign.")
def invariance(s):
    base = s.call("pearson", X, Y)
    expect.close(s.call("pearson", [100 * v + 3 for v in X], Y), base, kind="closed_form", what="pearson(100 x + 3, y)")
    expect.close(s.call("pearson", X, [-v for v in Y]), -base, kind="closed_form", what="pearson(x, -y)")


@check("spearman agrees with scipy, ties included", concept="stat.pearson_spearman",
       feedback="Rank each series with average ranks for ties (`stats.rankdata`), then take Pearson's correlation of the "
       "ranks. Ranking with `argsort` gives tied values different ranks.")
def spearman_ties(s):
    a = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3]
    b = [2, 7, 1, 8, 2, 8, 1, 8, 2, 8]
    expect.close(s.call("spearman", a, b), stats.spearmanr(a, b).statistic, kind="closed_form", what="spearman(a, b) with ties")
    expect.close(s.call("spearman", STC_R, BRENT_R), stats.spearmanr(STC_R, BRENT_R).statistic, kind="closed_form",
                 what="spearman(stc_returns, brent_returns)")


@check("One mistyped return: Pearson collapses, Spearman does not", category="edge", concept="ds.outlier_rules",
       feedback="An extreme value dominates every product of deviations, but in ranks it is simply the largest. Both "
       "functions should reproduce scipy's answers with the outlier in place.")
def outlier(s):
    bad = STC_R.copy()
    bad.iloc[100] = 9.9
    expect.close(s.call("pearson", bad, BRENT_R), stats.pearsonr(bad, BRENT_R).statistic, kind="closed_form",
                 what="pearson(returns with one mistyped value, brent_returns)")
    expect.close(s.call("spearman", bad, BRENT_R), stats.spearmanr(bad, BRENT_R).statistic, kind="closed_form",
                 what="spearman(returns with one mistyped value, brent_returns)")


@check("The Fisher interval for 0.2 from 782 pairs", concept="stat.correlation_inference",
       feedback="Move to Fisher's scale with artanh, add and subtract the normal quantile over sqrt(n - 3), and move back "
       "with tanh.")
def interval(s):
    got = s.call("correlation_interval", 0.2, 782)
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`correlation_interval(0.2, 782)` should return (low, high), but it returned {short(got)}.")
    low, high = fisher(0.2, 782, 0.95)
    expect.close(got[0], low, kind="numerical", what="correlation_interval(0.2, 782)[0]")
    expect.close(got[1], high, kind="numerical", what="correlation_interval(0.2, 782)[1]")


@check("Near 1 the interval is lopsided and stays below 1; other levels", category="edge", concept="stat.correlation_inference",
       feedback="Build the interval on the artanh scale, never as r plus or minus a standard error on the original scale, "
       "which can pass 1. Pass `level` through to the normal quantile.")
def lopsided(s):
    for r, n, level in [(0.95, 40, 0.95), (-0.6, 25, 0.99), (0.3, 39, 0.90)]:
        got = s.call("correlation_interval", r, n, level)
        low, high = fisher(r, n, level)
        expect.close(got[0], low, kind="numerical", what=f"correlation_interval({r}, {n}, {level})[0]")
        expect.close(got[1], high, kind="numerical", what=f"correlation_interval({r}, {n}, {level})[1]")
    got = s.call("correlation_interval", 0.95, 40)
    expect.true(got[1] < 1 and (0.95 - got[0]) > (got[1] - 0.95),
                "`correlation_interval(0.95, 40)` should stay below 1 and reach further down than up.")


@check("The broker's level correlation", concept="stat.pearson_spearman",
       feedback="The broker correlated the two price series themselves, not their returns.")
def levels(s):
    expect.close(s.call("pearson", STC, BRENT), stats.pearsonr(STC, BRENT).statistic, kind="closed_form", what="pearson(stc, brent)")


@check("Series are accepted and not changed", category="quality", concept="stat.pearson_spearman",
       feedback="Convert inputs to arrays and compute from them; never subtract the mean from the caller's Series in place.")
def no_mutation(s):
    s.expect_no_mutation("pearson", STC_R.copy(), BRENT_R.copy())
    s.expect_no_mutation("spearman", STC_R.copy(), BRENT_R.copy())
