import numpy as np
import pandas as pd

from qcheck import check, expect

_values = pd.read_csv("model_portfolios.csv", index_col="date", parse_dates=True)["growth"]
_r = _values.pct_change().dropna()
_total = _values.iloc[-1] / _values.iloc[0] - 1
DRAG = _r.mean() * 252 - ((1 + _total) ** (252 / len(_r)) - 1)
HALF_VAR = (_r.std() * np.sqrt(252)) ** 2 / 2
ROBUST = 1.4826 * np.median(np.abs(_r - _r.median())) * np.sqrt(252)
SHARE = float((_r <= np.quantile(_r, 0.05)).mean())
MONTHLY = _values.resample("ME").last().pct_change().std() * np.sqrt(12)


@check("drag and half_variance computed")
def e1(s):
    expect.close(s.var("drag"), DRAG, tol=1e-6, what="drag")
    expect.close(s.var("half_variance"), HALF_VAR, tol=1e-6, what="half_variance")


@check("robust_vol computed")
def e2(s):
    expect.close(s.var("robust_vol"), ROBUST, tol=1e-4, what="robust_vol")


@check("share_below computed")
def e3(s):
    expect.close(s.var("share_below"), SHARE, tol=1e-9, what="share_below")


@check("monthly_vol computed")
def e4(s):
    expect.close(s.var("monthly_vol"), MONTHLY, tol=1e-6, what="monthly_vol")
