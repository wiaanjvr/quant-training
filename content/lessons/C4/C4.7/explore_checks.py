import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
_rf = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"] / 252
_nav = pd.read_csv("corvid_nav.csv", parse_dates=["date"]).set_index("date")["nav"]
_d = pd.concat({"p": _nav.pct_change(), "m": _index.pct_change(), "f": _rf}, axis=1).dropna()
_ep, _em = (_d["p"] - _d["f"]).to_numpy(), (_d["m"] - _d["f"]).to_numpy()
_fit = stats.linregress(_em, _ep)
BETA = _fit.slope
RAW = 252 * stats.linregress(_d["m"], _d["p"]).intercept
_X = np.column_stack([np.ones(len(_em)), _em])
_e = _ep - _X @ np.array([_fit.intercept, _fit.slope])
_inv = np.linalg.inv(_X.T @ _X)
_white = np.sqrt((_inv @ ((_X * _e[:, None]).T @ (_X * _e[:, None])) @ _inv)[1, 1])
WHITE_RATIO = _white / _fit.stderr


@check("beta_cov computed")
def e1(s):
    expect.close(s.var("beta_cov"), BETA, tol=1e-6, what="beta_cov")


@check("raw_intercept computed")
def e2(s):
    expect.close(s.var("raw_intercept"), RAW, tol=1e-5, what="raw_intercept")


@check("sml_slope computed")
def e3(s):
    table = s.var("table")
    expected = stats.linregress(table["beta"], table["mean_excess"]).slope
    expect.close(s.var("sml_slope"), expected, tol=1e-6, what="sml_slope")


@check("white_ratio computed")
def e4(s):
    expect.close(s.var("white_ratio"), WHITE_RATIO, tol=1e-3, what="white_ratio")
