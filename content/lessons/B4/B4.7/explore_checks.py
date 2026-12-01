import numpy as np
import pandas as pd

from qcheck import check, expect

_f = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_r = _f.pct_change().dropna()
_m = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna().reindex(_r.index).to_numpy()


def _fit(y, x):
    X = np.column_stack([np.ones(len(x)), x])
    coef = np.linalg.solve(X.T @ X, X.T @ y)
    e = y - X @ coef
    se = np.sqrt(np.diag(e @ e / (len(y) - 2) * np.linalg.inv(X.T @ X)))
    return coef, se


_h = _r["HAEF"].to_numpy()
BETA = _fit(_h, _m)[0][1]
REVERSE = _fit(_m, _h)[0][1]
_c, _se = _fit(_r["MWEF"].to_numpy(), _m)
MWEF_T = _c[0] / _se[0]


@check("beta_from_correlation computed")
def e1(s):
    expect.close(s.var("beta_from_correlation"), BETA, tol=1e-6, what="beta_from_correlation")


@check("reverse_slope computed")
def e2(s):
    expect.close(s.var("reverse_slope"), REVERSE, tol=1e-6, what="reverse_slope")


@check("mwef_t computed")
def e3(s):
    expect.close(s.var("mwef_t"), MWEF_T, tol=1e-3, what="mwef_t")


@check("resid_corr computed")
def e4(s):
    value = s.var("resid_corr")
    expect.true(abs(float(value)) < 1e-9, "resid_corr should be the correlation of Halberd's residuals with the index's returns.")
