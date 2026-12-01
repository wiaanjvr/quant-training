import pandas as pd

from qcheck import check, expect


@check("fcf_wrong subtracts a negative capex")
def e1(s):
    wrong = s.var("fcf_wrong")
    expect.close(float(pd.Series(wrong).iloc[-1]), 22.96 + 50.20, tol=1e-6, what="fcf_wrong for FY2025")


@check("cash_tied_up by slower payment")
def e2(s):
    expect.close(float(s.var("cash_tied_up")), 71.27 - 215.0 * 47 / 365, tol=0.01, what="cash_tied_up")


@check("Sable Therapeutics' FY2025 cash flow")
def e3(s):
    sbt = s.var("sbt")
    row = sbt.iloc[0] if isinstance(sbt, pd.DataFrame) else sbt
    expect.true(row["ticker"] == "SBT" and int(row["fiscal_year"]) == 2025, "sbt should be SBT's FY2025 row")


@check("accruals by year")
def e4(s):
    accruals = pd.Series(s.var("accruals"))
    expect.close(float(accruals.iloc[-1]), 28.98 - 22.96, tol=1e-6, what="accruals for FY2025")
    expect.close(float(accruals.iloc[0]), 17.00 - 21.00, tol=1e-6, what="accruals for FY2021")
