import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

PRICES = pd.read_csv("dual_listing.csv", parse_dates=["date"]).set_index("date")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")


def ref_discount(hopl, honv, gbp, eur, ratio=2.0):
    idx = hopl.dropna().index.intersection(honv.dropna().index).intersection(gbp.dropna().index).intersection(eur.dropna().index).sort_values()
    return pd.Series(np.log(ratio * hopl[idx].to_numpy() * gbp[idx].to_numpy() / (honv[idx].to_numpy() * eur[idx].to_numpy())), index=idx)


def ref_df(x):
    x = np.asarray(x, float)
    y, z = np.diff(x), x[:-1]
    zc = z - z.mean()
    gamma = (zc @ (y - y.mean())) / (zc @ zc)
    resid = (y - y.mean()) - gamma * zc
    se = math.sqrt(resid @ resid / (len(y) - 2) / (zc @ zc))
    return gamma / se, 1 + gamma


DISC = ref_discount(PRICES["HOPL"], PRICES["HONV"], FX["GBP"], FX["EUR"])


def ref_z(d, window):
    v = d.to_numpy()
    out = [(v[i] - v[i - window + 1:i + 1].mean()) / v[i - window + 1:i + 1].std(ddof=1) for i in range(window - 1, len(v))]
    return pd.Series(out, index=d.index[window - 1:])


@check("parity_discount: the London line against parity, in US dollars", concept="qr.pairs_cointegration",
       feedback="ln(ratio x HOPL x GBP) - ln(HONV x EUR) on each date, with each price converted by its own currency's "
       "rate (USD per unit) of the same date.")
def discount(s):
    got = s.call("parity_discount", PRICES["HOPL"], PRICES["HONV"], FX["GBP"], FX["EUR"])
    expect.true(isinstance(got, pd.Series) and len(got) == len(DISC), f"`parity_discount(...)` should return a Series with one value per date ({len(DISC)}); it returned {short(got)}.")
    expect.true(np.allclose(got.to_numpy(float), DISC.to_numpy(), rtol=0, atol=1e-12), "`parity_discount(...)` differs from ln(2 HOPL GBP) - ln(HONV EUR).")


@check("Series on different dates, and another ratio", category="edge", concept="qr.pairs_cointegration",
       feedback="Use the dates all four series have, in date order, and the ratio you are given.")
def misaligned(s):
    hopl = PRICES["HOPL"].iloc[::-1]
    honv = PRICES["HONV"].drop(PRICES.index[300:320])
    got = s.call("parity_discount", hopl, honv, FX["GBP"], FX["EUR"], 1.5)
    ref = ref_discount(hopl, honv, FX["GBP"], FX["EUR"], 1.5)
    expect.true(isinstance(got, pd.Series) and list(pd.DatetimeIndex(got.index)) == list(ref.index), "`parity_discount(...)` should be indexed by the common dates, in order.")
    expect.true(np.allclose(got.to_numpy(float), ref.to_numpy(), atol=1e-12), "`parity_discount(..., ratio=1.5)` has the wrong values.")


@check("stationarity: the Dickey-Fuller test of a known spread", concept="qr.stationarity_intro",
       feedback="Regress the daily change of the discount on an intercept and its previous value; the t of that slope with "
       "classical standard errors (RSS / (m - 2)); phi = 1 + slope; half-life ln(0.5) / ln(phi); the mean of the discount.")
def test_stationarity(s):
    got = s.call("stationarity", DISC)
    t, phi = ref_df(DISC)
    expect.close(got["df_t"], t, kind="numerical", what='stationarity(discount)["df_t"]')
    expect.close(got["phi"], phi, kind="numerical", what='stationarity(discount)["phi"]')
    expect.close(got["half_life"], math.log(0.5) / math.log(phi), kind="numerical", what='stationarity(discount)["half_life"]')
    expect.close(got["mean"], DISC.mean(), kind="numerical", what='stationarity(discount)["mean"]')


@check("stationarity on a spread that never comes back", category="edge", concept="qr.mean_reversion",
       feedback="When phi is at or above one the half-life is inf: a deviation never halves.")
def drifting(s):
    x = np.cumsum(np.r_[0.0, np.full(99, 0.01)]) ** 1.2
    got = s.call("stationarity", pd.Series(x))
    expect.true(got["half_life"] == float("inf"), f'`stationarity(a series that only grows)["half_life"]` should be inf (phi {got["phi"]:.3f}); it is {got["half_life"]}.')


@check("zscores: a trailing window", concept="qr.spread_trading",
       feedback="For each date from the window-th: the value minus the mean of the last `window` values (itself included), "
       "over their sample standard deviation (ddof=1), dated by its last day.")
def z(s):
    got = s.call("zscores", DISC, 126)
    ref = ref_z(DISC, 126)
    expect.true(isinstance(got, pd.Series) and list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`zscores(discount, 126)` should have {len(ref)} values from {ref.index[0].date()}.")
    expect.true(np.allclose(got.to_numpy(float), ref.to_numpy(), atol=1e-9), "`zscores(discount, 126)` has the wrong values.")


@check("No look-ahead in the z-score", concept="qr.look_ahead_bias",
       feedback="A z-score dated t uses the discount up to t only: a trailing rolling window, never a centred one or the "
       "whole history's mean.")
def auditor(s):
    s.expect_no_lookahead("zscores", DISC.copy(), 63)


@check("Nothing passed in is changed", category="quality", concept="qr.pairs_cointegration",
       feedback="Align and compute into new objects.")
def no_mutation(s):
    s.expect_no_mutation("parity_discount", PRICES["HOPL"].copy(), PRICES["HONV"].copy(), FX["GBP"].copy(), FX["EUR"].copy())
    s.expect_no_mutation("zscores", DISC.copy(), 126)
