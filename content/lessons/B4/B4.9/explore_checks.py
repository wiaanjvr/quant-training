import numpy as np
import pandas as pd

from qcheck import check, expect

_f = pd.read_csv("fund_prices.csv", parse_dates=["date"])
_r = _f[_f["fund_id"] == "HAEF"].set_index("date")["nav"].pct_change().dropna().to_numpy()


@check("median_se computed")
def e1(s):
    value = float(s.var("median_se"))
    expect.true(0.00028 < value < 0.00040, "median_se should be the standard deviation of the 2,000 resampled medians.")


@check("iid_ac and block_ac computed")
def e2(s):
    a, b = float(s.var("iid_ac")), float(s.var("block_ac"))
    expect.true(abs(a) < 0.02, "iid_ac should be the average lag-1 autocorrelation of absolute returns over single-day resamples.")
    expect.true(0.19 < b < 0.29, "block_ac should be the same average over resamples of circular 21-day blocks.")


@check("share_worse computed")
def e3(s):
    value = float(s.var("share_worse"))
    expect.true(0.50 < value < 0.62, "share_worse should be the share of resampled worst drawdowns below -0.2486.")
