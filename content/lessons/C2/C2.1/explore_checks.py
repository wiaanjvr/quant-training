import pandas as pd

from qcheck import check, expect


@check("periods counts the gaps between FY2021 and FY2025")
def e1(s):
    expect.equal(s.var("periods"), 4, what="periods")
    first, last = s.var("first"), s.var("last")
    expect.close(s.var("revenue_cagr"), (last / first) ** 0.25 - 1, what="revenue_cagr")


@check("Garrowby Bank's gross margin is 1.0")
def e2(s):
    expect.equal(s.var("ticker"), "GRB", what="ticker")
    margins = s.var("margins")
    expect.true(isinstance(margins, pd.DataFrame) and (margins["gross_margin"] == 1.0).all(), "margins should be GRB's")


@check("Sable Therapeutics' EBITDA and operating margins")
def e3(s):
    expect.equal(s.var("ticker"), "SBT", what="ticker")
    margins = s.var("margins")
    expect.true(isinstance(margins, pd.DataFrame) and margins.loc[2025, "operating_margin"] < 0, "margins should be SBT's")


@check("view has lines down the side and years across")
def e4(s):
    view = s.var("view")
    expect.true(isinstance(view, pd.DataFrame), "view should be a DataFrame")
    expect.true("revenue_m" in view.index and "net_income_m" in view.index, "view's rows should be the lines")
    expect.true(2021 in view.columns and 2025 in view.columns, "view's columns should be the fiscal years")
