import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_r = pd.read_csv("thursley_record.csv")
_a = (_r["fund_return"] - _r["benchmark_return"]).to_numpy()[:12]
_t = stats.t.ppf(0.975, 11)
FIRST = (12 * (_a.mean() - _t * _a.std(ddof=1) / np.sqrt(12)), 12 * (_a.mean() + _t * _a.std(ddof=1) / np.sqrt(12)))


@check("level changed to 0.99")
def e1(s):
    expect.close(s.var("level"), 0.99, tol=1e-12, what="level")


@check("first_year interval computed")
def e2(s):
    got = s.var("first_year")
    expect.true(isinstance(got, tuple) and len(got) == 2, "first_year should be a tuple (low, high).")
    expect.close(got[0], FIRST[0], tol=1e-6, what="first_year[0]")
    expect.close(got[1], FIRST[1], tol=1e-6, what="first_year[1]")


@check("coverage_t is about 0.95")
def e3(s):
    value = s.var("coverage_t")
    expect.true(isinstance(value, float) and 0.93 < value < 0.97, "coverage_t should be the share of simulated intervals containing 0.")


@check("coverage_z with six months is about 0.89")
def e4(s):
    value = s.var("coverage_z")
    expect.true(isinstance(value, float) and 0.86 < value < 0.92,
                "coverage_z should use records of 6 months and the multiplier 1.96.")
