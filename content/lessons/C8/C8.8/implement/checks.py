import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

LOCAL = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
FX["USD"] = 1.0
CUR = pd.read_csv("securities.csv").set_index("ticker")["currency"]
USD = LOCAL * FX.reindex(LOCAL.index)[CUR[LOCAL.columns]].to_numpy()
ENDS = USD.index.to_series().groupby(USD.index.to_period("M")).max()
MONTHLY = USD.loc[ENDS.to_numpy()]


def ref_scores(m, lookback, skip):
    v = m.to_numpy()
    out = np.full(v.shape, np.nan)
    for i in range(lookback, len(v)):
        out[i] = v[i - skip] / v[i - lookback] - 1
    return pd.DataFrame(out, index=m.index, columns=m.columns)


def ref_spreads(scores, m, n):
    v = m.to_numpy()
    xs, ts = {}, {}
    for i in range(len(v) - 1):
        s = scores.iloc[i].to_numpy()
        if np.isnan(s).any():
            continue
        r = v[i + 1] / v[i] - 1
        order = np.argsort(s, kind="stable")  # ties to the earlier column
        xs[m.index[i + 1]] = r[order[-n:]].mean() - r[order[:n]].mean()
        ts[m.index[i + 1]] = float(np.sum(np.sign(s) * r) / len(s))
    return pd.Series(xs), pd.Series(ts)


def same_series(got, ref, label):
    expect.true(isinstance(got, pd.Series), f"`{label}` should return a Series indexed by the month earned; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`{label}` should have one value per month earned ({len(ref)}, from {ref.index[0].date()}); it has {len(got)}"
                + (f", from {pd.Timestamp(got.index[0]).date()}." if len(got) else "."))
    expect.seq_close(list(got.to_numpy(float)), list(ref.to_numpy()), tol=1e-12, what=label)


@check("momentum_scores: 6-1 on the sixty shares", concept="qr.time_series_momentum",
       feedback="At each month end t: the close skip month ends ago over the close lookback month ends ago, minus one; "
       "NaN until lookback month ends exist.")
def scores(s):
    got = s.call("momentum_scores", MONTHLY, 6, 1)
    ref = ref_scores(MONTHLY, 6, 1)
    expect.true(isinstance(got, pd.DataFrame) and got.shape == ref.shape, f"`momentum_scores(monthly, 6, 1)` should be a DataFrame shaped like `monthly`; it returned {short(got)}.")
    ok = np.allclose(got.to_numpy(float), ref.to_numpy(), rtol=1e-12, equal_nan=True)
    expect.true(ok, "`momentum_scores(monthly, 6, 1)` differs from P(t - 1) / P(t - 6) - 1 at some month ends (or has values where it should be NaN).")


@check("No look-ahead in the scores", concept="qr.look_ahead_bias",
       feedback="A score dated t may use closes up to t only: shift backwards in time (shift(skip)), never forwards.")
def auditor(s):
    s.expect_no_lookahead("momentum_scores", MONTHLY.copy(), 12, 1)


@check("xs_momentum: winners minus losers", concept="port.momentum_factor",
       feedback="At each month end with every score present: rank(method='first'); the mean next-month return of the top n "
       "minus the bottom n; indexed by the next month end, the month in which it is earned.")
def cross_sectional(s):
    sc = ref_scores(MONTHLY, 6, 1)
    same_series(s.call("xs_momentum", sc, MONTHLY, 12), ref_spreads(sc, MONTHLY, 12)[0], "xs_momentum(scores, monthly, 12)")


@check("ts_momentum: each share against its own past", concept="qr.time_series_momentum",
       feedback="Each share's weight is the sign of its own score over the number of shares; the month's return is the "
       "weighted next-month return.")
def time_series(s):
    sc = ref_scores(MONTHLY, 6, 1)
    same_series(s.call("ts_momentum", sc, MONTHLY), ref_spreads(sc, MONTHLY, 12)[1], "ts_momentum(scores, monthly)")


@check("A missing close removes that month from both", category="edge", concept="qr.backtest_engine",
       feedback="Skip any month end at which a score is missing; use the lookback and n you are given.")
def gaps(s):
    m = MONTHLY.copy()
    m.iloc[9, 4] = np.nan
    sc = ref_scores(m, 3, 1)
    xs, ts = ref_spreads(sc, m.ffill(), 10)
    sc_in = sc.copy()
    got = s.call("xs_momentum", sc_in, m.ffill(), 10)
    same_series(got, xs, "xs_momentum(scores_with_a_gap, monthly, 10)")


@check("ar1_half_life on a series that reverts", concept="qr.mean_reversion",
       feedback="Regress x_t on an intercept and x_(t-1) by OLS; phi is the slope and the half-life ln(0.5) / ln(phi).")
def half_life(s):
    rng = np.random.default_rng(20261212)
    x = [0.0]
    for _ in range(599):
        x.append(0.2 + 0.85 * x[-1] + rng.normal(0, 0.1))
    phi = np.polyfit(x[:-1], x[1:], 1)[0]
    got = s.call("ar1_half_life", x)
    expect.close(got["phi"], phi, kind="numerical", what='ar1_half_life(x)["phi"]')
    expect.close(got["half_life"], math.log(0.5) / math.log(phi), kind="numerical", what='ar1_half_life(x)["half_life"]')


@check("ar1_half_life when nothing reverts", category="edge", concept="qr.mean_reversion",
       feedback="With phi at or above 1 a deviation never halves: return inf. With phi at or below 0 the series flips sign "
       "each period and a half-life means nothing: return nan.")
def no_reversion(s):
    grow = [1.05 ** k for k in range(40)]
    got = s.call("ar1_half_life", grow)
    expect.true(got["half_life"] == float("inf"), f'`ar1_half_life(growing)["half_life"]` should be inf (phi {got["phi"]:.3f}); it is {got["half_life"]}.')
    flip = [(-0.5) ** k + 0.01 * k for k in range(40)]
    got = s.call("ar1_half_life", flip)
    expect.true(isinstance(got["half_life"], float) and math.isnan(got["half_life"]),
                f'`ar1_half_life(alternating)["half_life"]` should be nan (phi {got["phi"]:.3f}); it is {got["half_life"]}.')


@check("Nothing passed in is changed", category="quality", concept="qr.time_series_momentum",
       feedback="Compute into new objects; never fill or sort the caller's prices or scores.")
def no_mutation(s):
    s.expect_no_mutation("momentum_scores", MONTHLY.copy(), 6, 1)
    s.expect_no_mutation("xs_momentum", ref_scores(MONTHLY, 6, 1), MONTHLY.copy(), 12)
