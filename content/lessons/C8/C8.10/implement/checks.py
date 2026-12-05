import numpy as np
import pandas as pd

from qcheck import check, expect, short

LEVELS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
LABELS = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]


def ref_indicators(lv, vw=21, tw=63, limit=0.20):
    v = lv.to_numpy()
    r = np.r_[np.nan, v[1:] / v[:-1] - 1]
    rows = {}
    for i in range(max(vw, tw - 1), len(v)):
        vol = np.std(r[i - vw + 1:i + 1], ddof=1) * np.sqrt(252)
        trend = v[i] / v[i - tw + 1:i + 1].mean() - 1
        rows[lv.index[i]] = (vol, trend, int(vol > limit or trend < 0))
    return pd.DataFrame(rows, index=["vol", "trend", "stress"]).T


def ref_rates(flags, labels):
    common = flags.index.intersection(labels.index)
    f = flags[common].to_numpy() == 1
    st = labels[common].isin(["bear", "high_volatility"]).to_numpy()
    return {"flag_share": f.mean(), "precision": st[f].mean(), "recall": f[st].mean(), "agreement": (f == st).mean()}


IND = ref_indicators(LEVELS)


def same_indicators(s, lv, label, *args):
    got = s.call("regime_indicators", lv, *args)
    ref = ref_indicators(lv, *args)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == ["vol", "trend", "stress"],
                f"`regime_indicators({label})` should return a DataFrame with the columns vol, trend, stress; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`regime_indicators({label})` should have one row per date from the first with both windows full ({len(ref)}, from "
                f"{ref.index[0].date()}); it has {len(got)}" + (f", from {pd.Timestamp(got.index[0]).date()}." if len(got) else "."))
    for c in ("vol", "trend"):
        expect.true(np.allclose(got[c].to_numpy(float), ref[c].to_numpy(float), rtol=1e-9),
                    f"`regime_indicators({label})['{c}']` has the wrong values.")
    expect.true((got["stress"].to_numpy(float) == ref["stress"].to_numpy(float)).all(), f"`regime_indicators({label})['stress']` has the wrong flags.")


@check("regime_indicators on the firm's index", concept="qr.regime_indicators",
       feedback="vol: the sample sd of the last vol_window daily simple returns, times sqrt(252); trend: the level over the "
       "mean of the last trend_window levels, minus one; stress: 1 when vol > vol_limit or trend < 0; rows from the first "
       "date with both.")
def indicators(s):
    same_indicators(s, LEVELS, "levels")


@check("No look-ahead in the indicators", concept="qr.look_ahead_bias",
       feedback="Each row may use levels up to its own date: trailing windows labelled by their last day.")
def auditor(s):
    s.expect_no_lookahead("regime_indicators", LEVELS.copy(), 21, 63, 0.20)


@check("Other windows and limits", category="edge", concept="qr.rolling_estimation",
       feedback="Use the windows and the limit you are given; the first row is where the longer window first fills.")
def other(s):
    same_indicators(s, LEVELS, "levels, 63, 21, 0.25", 63, 21, 0.25)


@check("conditional_rates: the flag against the hindsight labels", concept="prob.conditional",
       feedback="On the dates both have: the share of days flagged; P(stress label | flag) among flagged days; P(flag | "
       "stress label) among days labelled bear or high_volatility; the share of days on which they agree.")
def rates(s):
    got = s.call("conditional_rates", IND["stress"], LABELS)
    ref = ref_rates(IND["stress"], LABELS)
    expect.true(isinstance(got, dict), f"`conditional_rates(flags, labels)` should return a dict; it returned {short(got)}.")
    for k, v in ref.items():
        expect.close(got[k], v, kind="numerical", what=f'conditional_rates(flags, labels)["{k}"]')


@check("conditional_rates on series that do not line up", category="edge", concept="prob.conditional",
       feedback="Use only the dates both series have.")
def misaligned(s):
    flags = IND["stress"].iloc[100:400]
    labels = LABELS.iloc[::-1]
    got = s.call("conditional_rates", flags, labels)
    for k, v in ref_rates(flags, labels).items():
        expect.close(got[k], v, kind="numerical", what=f'conditional_rates(part_of_the_flags, reversed_labels)["{k}"]')


@check("Nothing passed in is changed", category="quality", concept="qr.regime_indicators",
       feedback="Compute into new objects.")
def no_mutation(s):
    s.expect_no_mutation("regime_indicators", LEVELS.copy())
    s.expect_no_mutation("conditional_rates", IND["stress"].copy(), LABELS.copy())
