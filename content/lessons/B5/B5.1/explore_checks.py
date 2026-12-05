import math

import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect

_r = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna().to_numpy()
GAP = stats.norm.logpdf(_r, _r.mean(), _r.std(ddof=1)).sum() - stats.norm.logpdf(_r, _r.mean(), _r.std()).sum()


def _fit(x, df=None):
    """Polished maximum: Nelder-Mead from scipy's own fit (or over loc and log scale with df fixed)."""
    if df is None:
        d0, l0, s0 = stats.t.fit(x)
        f = lambda p: -stats.t.logpdf(x, math.exp(p[2]), p[0], math.exp(p[1])).sum()
        start = [l0, math.log(s0), math.log(d0)]
    else:
        f = lambda p: -stats.t.logpdf(x, df, p[0], math.exp(p[1])).sum()
        start = [float(np.median(x)), math.log(x.std())]
    res = optimize.minimize(f, start, method="Nelder-Mead", options={"xatol": 1e-11, "fatol": 1e-11, "maxiter": 40000})
    return res


DF30 = -_fit(_r, 30.0).fun
_p = _fit(_r).x
THETA = np.array([math.exp(_p[2]), _p[0], math.exp(_p[1])])
DF_LOG = math.exp(_fit(np.log1p(_r)).x[2])


def _se_df():
    f = lambda t: -stats.t.logpdf(_r, t[0], t[1], t[2]).sum()
    h = 1e-4 * np.abs(THETA)
    H = np.empty((3, 3))
    for i in range(3):
        for j in range(3):
            def at(a, b):
                t = THETA.copy()
                t[i] += a * h[i]
                t[j] += b * h[j]
                return f(t)
            H[i, j] = (at(1, 1) - at(1, -1) - at(-1, 1) + at(-1, -1)) / (4 * h[i] * h[j])
    return math.sqrt(np.linalg.inv(H)[0, 0])


SE_DF = _se_df()


@check("gap computed")
def e1(s):
    expect.close(s.var("gap"), GAP, tol=1e-6, what="gap")


@check("loglik_df30 computed")
def e2(s):
    expect.close(s.var("loglik_df30"), DF30, tol=1e-2, what="loglik_df30")


@check("se_df computed")
def e3(s):
    expect.close(s.var("se_df"), SE_DF, rel=1e-2, what="se_df")


@check("df_log computed")
def e4(s):
    expect.close(s.var("df_log"), DF_LOG, rel=1e-3, what="df_log")
