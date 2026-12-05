import numpy as np
import pandas as pd

from qcheck import check, expect, short

F = pd.read_csv("fund_prices.csv", parse_dates=["date"])
K = F[F["fund_id"] == "KGLD"].set_index("date")
PREMIUM = K["market_price"] / K["nav"] - 1


def reference(x, window, entry, exit):
    v = x.to_numpy()
    out, state = [], 0
    for i in range(window - 1, len(v)):
        part = v[i - window + 1:i + 1]
        z = (v[i] - part.mean()) / part.std(ddof=1)
        if state == 0:
            state = 1 if z <= -entry else (-1 if z >= entry else 0)
        elif -exit <= z <= exit:
            state = 0
        out.append(state)
    return pd.Series(out, index=x.index[window - 1:], dtype=float)


def agree(s, x, args, label):
    got = s.call("band_positions", x, *args)
    ref = reference(x, *args)
    expect.true(isinstance(got, pd.Series) and list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`band_positions({label})` should return one position per date from the window-th ({len(ref)}); it returned {short(got)}.")
    bad = np.asarray(got, float) != ref.to_numpy()
    expect.true(not bad.any(), f"`band_positions({label})` differs from the rule on {int(bad.sum())} day(s), the first {ref.index[int(np.argmax(bad))].date() if bad.any() else ''}.")


@check("The gold fund's premium, 63 days, bands at 2 and 0.5", concept="qr.spread_trading",
       feedback="A trailing z-score (the window's mean and sample sd, the day itself included); flat: enter at z <= -entry "
       "(+1) or z >= entry (-1); in a position: close when |z| <= exit.")
def kgld(s):
    agree(s, PREMIUM, (63, 2.0, 0.5), "premium, 63, 2.0, 0.5")


@check("Other bands", category="edge", concept="qr.spread_trading",
       feedback="Use the window and bands you are given.")
def other(s):
    agree(s, PREMIUM, (21, 1.5, 0.0), "premium, 21, 1.5, 0.0")


@check("No look-ahead", concept="qr.look_ahead_bias",
       feedback="Each position may use the premium up to its own date: a trailing window, never a centred one.")
def auditor(s):
    s.expect_no_lookahead("band_positions", PREMIUM.copy(), 63, 2.0, 0.5)
