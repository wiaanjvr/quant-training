import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_r = pd.read_csv("kittiwake_record.csv")
_a = (_r["fund_return"] - _r["benchmark_return"]).to_numpy()
_mean, _te = _a.mean() * 12, _a.std(ddof=1) * np.sqrt(12)


def _post(tau, s):
    v = 1 / (1 / tau**2 + 1 / s**2)
    return v * _mean / s**2, np.sqrt(v)


_m5, _s5 = _post(0.02, _te / np.sqrt(5))
P_FIVE = stats.norm.sf(0.015, _m5, _s5)
P_HALF = stats.beta.sf(0.5, 10 + int((_a > 0).sum()), 10 + int((_a <= 0).sum()))
GRID_MEAN = _post(0.02, _te)[0]


@check("tau changed to 0.04")
def e1(s):
    expect.close(s.var("tau"), 0.04, tol=1e-12, what="tau")


@check("p_five_years computed")
def e2(s):
    expect.close(s.var("p_five_years"), P_FIVE, tol=1e-4, what="p_five_years")


@check("p_half computed")
def e3(s):
    expect.close(s.var("p_half"), P_HALF, tol=1e-4, what="p_half")


@check("grid_mean computed")
def e4(s):
    expect.close(s.var("grid_mean"), GRID_MEAN, tol=2e-4, what="grid_mean")
