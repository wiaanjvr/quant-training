import pandas as pd

from qcheck import check, expect



@check("broker_median is the median of the broker's peers")
def e1(s):
    table = s.var("table")
    peers = s.var("broker_peers")
    expect.close(s.var("broker_median"), float(table.loc[list(peers), "ev_ebitda"].median()), rel=1e-9, what="broker_median")


@check("VRC removed from broker_peers")
def e2(s):
    peers = list(s.var("broker_peers"))
    expect.true("VRC" not in peers and len(peers) >= 2, "broker_peers should no longer contain VRC")


@check("bkl_implied_price from the median EV/EBITDA of the other Industrials")
def e3(s):
    fundamentals = pd.read_csv("fundamentals.csv")
    fy = fundamentals[fundamentals["fiscal_year"] == 2025].set_index("ticker")
    balance_sheet = pd.read_csv("balance_sheet.csv")
    cash = balance_sheet[(balance_sheet["fiscal_year"] == 2025) & (balance_sheet["ticker"] == "BKL")]["cash_m"].iloc[0]
    others = ["ASE", "CFA", "DVR", "FLM", "STC"]
    table = s.var("table")
    median = float(table.loc[others, "ev_ebitda"].median())
    expected = (median * fy.loc["BKL", "ebitda_m"] - (fy.loc["BKL", "total_debt_m"] - cash)) / fy.loc["BKL", "shares_m"]
    expect.close(s.var("bkl_implied_price"), float(expected), rel=1e-6, what="bkl_implied_price")
