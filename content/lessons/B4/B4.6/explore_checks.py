import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_stc = _p[_p["ticker"] == "STC"].set_index("date")["close"].pct_change().dropna()
_c = pd.read_csv("commodities.csv", parse_dates=["date"])
_brent = _c[_c["commodity"] == "brent"].set_index("date")["price_usd"].pct_change().dropna()
_index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
RETURN_CORR = _stc.corr(_brent)
_bad = _stc.copy()
_bad.iloc[100] = 9.9
PEARSON_BAD, SPEARMAN_BAD = _bad.corr(_brent), stats.spearmanr(_bad, _brent).statistic
_xy, _xz, _yz = _stc.corr(_brent), _stc.corr(_index), _brent.corr(_index)
PARTIAL = (_xy - _xz * _yz) / np.sqrt((1 - _xz**2) * (1 - _yz**2))


@check("return_corr computed")
def e1(s):
    expect.close(s.var("return_corr"), RETURN_CORR, tol=1e-6, what="return_corr")


@check("share_above computed")
def e2(s):
    value = s.var("share_above")
    expect.true(isinstance(value, float) and 0.40 < value < 0.70,
                "share_above should be the share of 500 random-walk pairs with |level correlation| above 0.5.")


@check("pearson_bad and spearman_bad computed")
def e3(s):
    expect.close(s.var("pearson_bad"), PEARSON_BAD, tol=1e-6, what="pearson_bad")
    expect.close(s.var("spearman_bad"), SPEARMAN_BAD, tol=1e-6, what="spearman_bad")


@check("partial computed")
def e4(s):
    expect.close(s.var("partial"), PARTIAL, tol=1e-6, what="partial")
