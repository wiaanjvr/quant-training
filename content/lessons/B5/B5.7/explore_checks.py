import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
_r = _feed.pivot(index="date", columns="ticker", values="close").pct_change(fill_method=None).iloc[1:]
_amm = _r["AMM"].dropna().to_numpy()
_pair = _r[["AMM", "GRB"]].dropna()
_mad = 1.4826 * np.median(np.abs(_amm - np.median(_amm)))
_p = pd.read_csv("prices.csv", parse_dates=["date"])
_all = _p.pivot(index="date", columns="ticker", values="close").pct_change().dropna()


@check("vol_mad computed")
def e1(s):
    expect.close(s.var("vol_mad"), _mad * np.sqrt(252), rel=1e-3, what="vol_mad")


@check("pearson_feed and spearman_feed computed")
def e2(s):
    expect.close(s.var("pearson_feed"), _pair.corr().iloc[0, 1], tol=1e-6, what="pearson_feed")
    expect.close(s.var("spearman_feed"), stats.spearmanr(_pair["AMM"], _pair["GRB"])[0], tol=1e-6, what="spearman_feed")


@check("huber_big_k and huber_small_k computed")
def e3(s):
    expect.close(s.var("huber_big_k"), _amm.mean(), rel=1e-4, what="huber_big_k")
    expect.close(s.var("huber_small_k"), np.median(_amm), tol=2e-4, what="huber_small_k")


@check("cond_40 computed")
def e4(s):
    expect.true(float(s.var("cond_40")) > 1e15, "cond_40 should be the condition number of the 60 shares' sample covariance over the last 40 days.")
