import pandas as pd
from qcheck import check, expect


@check("revenue_2028 with three years of 12% growth")
def e1(s):
    expect.close(s.var("revenue_2028"), 1203.22 * 1.12 ** 3, rel=1e-6, what="revenue_2028")


@check("the balance check shows a growing gap")
def e2(s):
    gaps = s.var("gaps")
    expect.true(len(gaps) == 3 and abs(gaps[-1]) > abs(gaps[0]) > 0.001, "gaps should be non-zero and growing")


@check("history_growth holds TMH's actual revenue growth")
def e3(s):
    h = s.var("history_growth")
    expect.true(isinstance(h, pd.Series), "history_growth should be a Series")
    values = sorted(round(float(v), 4) for v in h.dropna())
    expect.true(len(values) == 4, "history_growth should have four growth rates, FY2022 to FY2025")
    expect.close(values[-1], round(1203.22 / 1053.57 - 1, 4), tol=1e-4, what="the largest growth rate")
