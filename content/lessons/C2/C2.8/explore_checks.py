import pandas as pd
from qcheck import check, expect


def statements():
    return pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv"), pd.read_csv("cash_flow.csv")


@check("tmh_days holds TMH's DSO, DIO and DPO by year")
def e1(s):
    days = s.var("tmh_days")
    expect.true(isinstance(days, pd.DataFrame), "tmh_days should be a DataFrame")
    inc, bal, _ = statements()
    i = inc[(inc.ticker == "TMH") & (inc.fiscal_year == 2025)].iloc[0]
    b = bal[(bal.ticker == "TMH") & (bal.fiscal_year == 2025)].iloc[0]
    want = {"dio": b.inventory_m / i.cost_of_sales_m * 365, "dpo": b.payables_m / i.cost_of_sales_m * 365}
    columns = {c.lower(): c for c in days.columns}
    for key, value in want.items():
        expect.true(key in columns, f"tmh_days should have a {key} column")
        expect.close(float(days[columns[key]].max()), value, rel=1e-6, what=f"tmh_days['{key}'].max()")


@check("sbt_underlying adds back the impairment")
def e2(s):
    expect.close(s.var("sbt_underlying"), -809.68 + 2177.51, tol=0.01, what="sbt_underlying")


@check("accruals: the FY2025 accrual ratio of every company")
def e3(s):
    acc = s.var("accruals")
    expect.true(isinstance(acc, pd.Series) and len(acc) == 60, "accruals should be a Series with one value per company")
    expect.close(float(acc.min()), -0.135964, tol=1e-5, what="accruals.min()")


@check("hxr_conversion is CFO over a loss")
def e4(s):
    expect.close(s.var("hxr_conversion"), 100.65 / -578.32, rel=1e-6, what="hxr_conversion")
