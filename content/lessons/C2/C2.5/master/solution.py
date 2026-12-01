import numpy as np
import pandas as pd

COLUMNS = ["dividend_yield", "earnings_cover", "fcf_cover_all_years", "payouts_cover_all_years", "flag"]


def income_screen(income, cash_flow, securities, prices, min_yield):
    """Yield, earnings cover and multi-year cash covers for every non-financial company above a yield."""
    latest = income[income["fiscal_year"] == income["fiscal_year"].max()].set_index("ticker")
    dps = latest["dividend_per_share"]
    eps = latest["net_income_m"] / latest["shares_weighted_m"]

    flows = cash_flow.assign(
        dividends=-cash_flow["dividends_paid_m"],
        buy_backs=(-cash_flow["shares_issued_repurchased_m"]).clip(lower=0),
    )
    totals = flows.groupby("ticker")[["free_cash_flow_m", "dividends", "buy_backs"]].sum()
    payouts = totals["dividends"] + totals["buy_backs"]

    screen = pd.DataFrame(index=dps.index)
    screen["dividend_yield"] = dps / prices.reindex(dps.index)
    screen["earnings_cover"] = (eps / dps).where(dps > 0)
    screen["fcf_cover_all_years"] = (totals["free_cash_flow_m"] / totals["dividends"]).where(totals["dividends"] > 0)
    screen["payouts_cover_all_years"] = (totals["free_cash_flow_m"] / payouts).where(payouts > 0)

    sector = securities.set_index("ticker")["sector"].reindex(screen.index)
    screen = screen[(sector != "Financials") & (screen["dividend_yield"] >= min_yield)]
    screen = screen.sort_index().sort_values("dividend_yield", ascending=False, kind="stable")
    screen["flag"] = np.select(
        [dps.reindex(screen.index) == 0, screen["fcf_cover_all_years"] < 1, screen["payouts_cover_all_years"] < 1],
        ["no dividend", "dividend not covered", "payouts not covered"],
        default="covered",
    )
    return screen[COLUMNS]


income = pd.read_csv("income_statement.csv")
cash_flow = pd.read_csv("cash_flow.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv")
price_now = prices[prices["date"] == "2026-10-30"].set_index("ticker")["close"]
print(income_screen(income, cash_flow, securities, price_now, 0.05).round(3).to_string())
