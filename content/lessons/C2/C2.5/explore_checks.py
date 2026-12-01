import pandas as pd

from qcheck import check, expect


@check("Fenland Electric's two kinds of cover")
def e1(s):
    expect.equal(s.var("ticker"), "FEL", what="ticker")


@check("year_end_eps for Cinder Gas")
def e2(s):
    eps = pd.Series(s.var("year_end_eps"))
    expect.close(float(eps.iloc[-1]), 113.21 / 10.1168, tol=1e-4, what="FY2025 year_end_eps")


@check("total_return including the dividend")
def e3(s):
    expect.close(float(s.var("total_return")), (85.58 + 6.119) / 98.25 - 1, tol=1e-4, what="total_return")


@check("eps_without_buybacks")
def e4(s):
    expect.close(float(s.var("eps_without_buybacks")), 113.21 / 12.6278, tol=1e-3, what="eps_without_buybacks")
