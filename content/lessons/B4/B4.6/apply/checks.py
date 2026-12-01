import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_prices = pd.read_csv("prices.csv", parse_dates=["date"])
RETURNS = _prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
REGIMES = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
_funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
CPIT = _funds[_funds["fund_id"] == "CPIT"].set_index("date")["nav"].pct_change()
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()


def corr(x, y):
    dx, dy = x - x.mean(), y - y.mean()
    return (dx * dy).sum() / math.sqrt((dx**2).sum() * (dy**2).sum())


def avg_reference(frame):
    """Every distinct pair once, from the columns as arrays."""
    cols = [frame[c].to_numpy(float) for c in frame.columns]
    values = [corr(cols[i], cols[j]) for i in range(len(cols)) for j in range(i + 1, len(cols))]
    return sum(values) / len(values)


@check("Three holdings by hand", concept="stat.pearson_spearman",
       feedback="Average the correlations of the distinct pairs only: with three holdings there are three pairs. Leave out "
       "the diagonal (each holding with itself, always 1) and do not count a pair twice.")
def three(s):
    rng = np.random.default_rng(20261281)
    m = rng.normal(0, 0.01, 200)
    frame = pd.DataFrame({"A": m + rng.normal(0, 0.01, 200), "B": 0.5 * m + rng.normal(0, 0.01, 200), "C": rng.normal(0, 0.01, 200)})
    expect.close(s.call("average_correlation", frame), avg_reference(frame), kind="closed_form", what="average_correlation(three holdings)")


@check("The whole universe", concept="stat.pearson_spearman",
       feedback="Sixty holdings have 1,770 distinct pairs; their average Pearson correlation over the three years is "
       "about 0.25.")
def universe(s):
    expect.close(s.call("average_correlation", RETURNS), avg_reference(RETURNS), kind="closed_form", what="average_correlation(returns)")


@check("By regime: correlation rises in stress", concept="stat.correlation_inference",
       feedback="Align the regime labels to the returns' dates, then for each regime, alphabetically, average the pairwise "
       "correlations computed from that regime's days only.")
def by_regime(s):
    got = s.call("correlation_by_regime", RETURNS, REGIMES)
    expect.true(isinstance(got, pd.Series), f"`correlation_by_regime(returns, regimes)` should return a Series, but it returned {short(got)}.")
    labels = REGIMES.reindex(RETURNS.index)
    names = sorted(labels.unique())
    expect.true(list(got.index) == names, f"`correlation_by_regime(returns, regimes)` should be indexed by {names}, in that order.")
    for name in names:
        expect.close(got[name], avg_reference(RETURNS[(labels == name).to_numpy()]), kind="closed_form",
                     what=f'correlation_by_regime(returns, regimes)["{name}"]')


@check("Regime labels on dates without returns are ignored", category="edge", concept="stat.correlation_inference",
       feedback="The regime file starts a day before the first return. Align on dates (`reindex`) rather than by position, "
       "so that each return is matched with its own day's regime.")
def alignment(s):
    shifted = RETURNS.iloc[200:500]
    got = s.call("correlation_by_regime", shifted, REGIMES)
    labels = REGIMES.reindex(shifted.index)
    for name in sorted(labels.unique()):
        expect.close(got[name], avg_reference(shifted[(labels == name).to_numpy()]), kind="closed_form",
                     what=f'correlation_by_regime(returns.iloc[200:500], regimes)["{name}"]')


@check("Rolling 63-day correlation of CPIT and the index", concept="stat.pearson_spearman",
       feedback="Each value is the Pearson correlation of the previous 63 days, the day itself included. "
       "`a.rolling(63).corr(b)` does this, aligned on dates.")
def rolling(s):
    got = s.call("rolling_correlation", CPIT, INDEX, 63)
    expect.true(isinstance(got, pd.Series) and len(got) == len(CPIT),
                f"`rolling_correlation(cpit, index, 63)` should return a Series as long as its inputs, but it returned {short(got)}.")
    a, b = CPIT.to_numpy(), INDEX.to_numpy()
    for end in (63, 300, 782):
        expected = corr(a[end - 62:end + 1], b[end - 62:end + 1])
        expect.close(got.iloc[end], expected, tol=1e-9, what=f"rolling_correlation(cpit, index, 63).iloc[{end}]")


@check("Nothing before a full window", category="edge", concept="ds.pandas_rolling",
       feedback="A trailing window of 63 returns needs 63 values: before that the correlation is undefined and should be "
       "NaN, not a correlation of fewer days.")
def warm_up(s):
    got = s.call("rolling_correlation", CPIT.dropna(), INDEX.dropna(), 63)
    expect.true(got.iloc[:62].isna().all() and not math.isnan(got.iloc[62]),
                "`rolling_correlation(..., 63)` should be NaN for the first 62 days and a number from the 63rd.")


@check("Nothing passed in is changed", category="quality", concept="stat.pearson_spearman",
       feedback="Select and align into new objects; never assign regime labels into the caller's DataFrame.")
def no_mutation(s):
    s.expect_no_mutation("correlation_by_regime", RETURNS.copy(), REGIMES.copy())
