import pandas as pd

from qcheck import check, expect


@check("Thornbury Bank's net debt")
def e1(s):
    expect.equal(s.var("ticker"), "THB", what="ticker")
    expect.true(s.var("company")["net_debt"].iloc[-1] < 0, "company should hold THB's figures")


@check("Tamar Homeware's inventory days")
def e2(s):
    expect.equal(s.var("ticker"), "TMH", what="ticker")
    company = s.var("company")
    expect.true(isinstance(company, pd.DataFrame) and "inventory_days" in company.columns, "add an inventory_days column")
    expect.close(float(company["inventory_days"].iloc[-1]), 192.86 / 683.44 * 365, tol=1e-6, what="FY2025 inventory days")


@check("The left merge shows FY2020")
def e3(s):
    both = s.var("both")
    expect.true(isinstance(both, pd.DataFrame) and (both["fiscal_year"] == 2020).any(), "both should include FY2020 rows")


@check("stressed_cover is about 1.19")
def e4(s):
    expect.close(s.var("stressed_cover"), 0.8 * 3802.03 / 2546.69, tol=0.005, what="stressed_cover")
