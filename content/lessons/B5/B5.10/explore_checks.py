import sqlite3

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

with sqlite3.connect("screening.db") as _con:
    _c = pd.read_sql("SELECT * FROM companies", _con, parse_dates=["listed_on", "delisted_on"])
_start, _end = pd.Timestamp("2021-01-01"), pd.Timestamp("2026-10-30")
_e = _c["delisted_on"].notna().to_numpy()
_x = ((_c["delisted_on"].fillna(_end) - _c["listed_on"]).dt.days / 365.25).to_numpy()
_n = ((_c["listed_on"].clip(lower=_start) - _c["listed_on"]).dt.days / 365.25).to_numpy()


def _km_at(entry, age):
    s = 1.0
    for t in np.unique(_x[_e]):
        if t > age:
            break
        s *= 1 - ((_x == t) & _e).sum() / ((entry < t) & (_x >= t)).sum()
    return s


@check("naive_50 computed")
def e1(s):
    expect.close(s.var("naive_50"), _km_at(np.zeros_like(_x), 50), tol=1e-6, what="naive_50")


@check("delayed_50 computed")
def e2(s):
    expect.close(s.var("delayed_50"), _km_at(_n, 50), tol=1e-6, what="delayed_50")


@check("at_risk_naive and at_risk_delayed computed")
def e3(s):
    expect.equal(int(s.var("at_risk_naive")), int((_x >= 10).sum()), what="at_risk_naive")
    expect.equal(int(s.var("at_risk_delayed")), int(((_n < 10) & (_x >= 10)).sum()), what="at_risk_delayed")


@check("tech_vs_utilities_p computed")
def e4(s):
    L = pd.Timestamp("2023-06-30")
    a = _c[(_c.listed_on <= L) & (_c.delisted_on.isna() | (_c.delisted_on > L))]
    years = (a.delisted_on.fillna(_end) - L).dt.days / 365.25
    out = a.delisted_on.notna()

    def data(sector):
        m = a.sector == sector
        return stats.CensoredData(uncensored=years[m & out].to_numpy(), right=years[m & ~out].to_numpy())

    expect.close(s.var("tech_vs_utilities_p"), stats.logrank(data("Technology"), data("Utilities")).pvalue, tol=1e-6, what="tech_vs_utilities_p")
