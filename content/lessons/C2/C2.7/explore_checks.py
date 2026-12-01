import matplotlib.pyplot as plt
import pandas as pd
from qcheck import check, expect


@check("tmh_common shows TMH's balance sheet as shares of total assets")
def e1(s):
    common = s.var("tmh_common")
    expect.true(isinstance(common, pd.DataFrame) and "inventory_m" in common.columns, "tmh_common should be a DataFrame with an inventory_m column")
    balance = pd.read_csv("balance_sheet.csv")
    tmh = balance[(balance["ticker"] == "TMH") & (balance["fiscal_year"] == 2025)].iloc[0]
    expect.close(float(common["inventory_m"].max()), tmh["inventory_m"] / tmh["total_assets_m"], tol=1e-9,
                 what="tmh_common['inventory_m'].max()")


@check("a seaborn chart of own_change by sector")
def e2(s):
    expect.true("sns." in s.source and len(plt.get_fignums()) > 0, "draw a seaborn chart of own_change")


@check("winsorised clips own_change at its 5th and 95th percentiles")
def e3(s):
    changes = s.var("changes")
    w = s.var("winsorised")
    low, high = changes["own_change"].quantile(0.05), changes["own_change"].quantile(0.95)
    expect.true(isinstance(w, pd.Series), "winsorised should be a Series")
    expect.close(float(w.max()), float(high), tol=1e-9, what="winsorised.max()")
    expect.close(float(w.min()), float(low), tol=1e-9, what="winsorised.min()")


@check("known holds only the years published by 27 February 2026")
def e4(s):
    known = s.var("known")
    expect.true(isinstance(known, pd.DataFrame) and int(known["fiscal_year"].max()) == 2024, "known should stop at FY2024")
