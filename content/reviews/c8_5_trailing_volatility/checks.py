import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

LEVELS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]


def reference(levels, window):
    r = (levels / levels.shift(1) - 1).iloc[1:]
    out = {}
    for end in range(window, len(r) + 1):
        part = r.iloc[end - window:end].to_numpy()
        out[r.index[end - 1]] = math.sqrt(((part - part.mean()) ** 2).sum() / (window - 1) * 252)
    return pd.Series(out)


def agree(s, levels, window, label):
    got, ref = s.call("trailing_volatility", levels, window), reference(levels, window)
    expect.true(isinstance(got, pd.Series), f"`trailing_volatility({label})` should return a Series indexed by date, but it returned {short(got)}.")
    expect.equal(len(got), len(ref), what=f"len(trailing_volatility({label}))")
    expect.equal(pd.Timestamp(got.index[0]), ref.index[0], what=f"trailing_volatility({label}).index[0]")
    for day in (ref.index[0], ref.idxmax(), ref.index[-1]):
        expect.close(got.loc[day], ref.loc[day], kind="numerical", what=f"trailing_volatility({label})[{day.date()}]")


@check("The index's 63-day trailing volatility", concept="qr.rolling_estimation",
       feedback="Daily simple returns; the sample standard deviation of the 63 ending on each date, times the square root "
       "of 252, dated by the last day of its window.")
def index_vol(s):
    agree(s, LEVELS, 63, "index_levels, 63")


@check("No value uses a later level", concept="qr.rolling_estimation",
       feedback="A centred window, or a window labelled by its first day, puts later returns into a value dated earlier.")
def no_lookahead(s):
    s.expect_no_lookahead("trailing_volatility", LEVELS, 21)


@check("Another window; the levels are not changed", category="edge", concept="qr.rolling_estimation",
       feedback="Use the window you are given, and compute returns into a new Series.")
def other(s):
    agree(s, LEVELS.iloc[200:], 21, "later_levels, 21")
    s.expect_no_mutation("trailing_volatility", LEVELS.copy(), 63)
