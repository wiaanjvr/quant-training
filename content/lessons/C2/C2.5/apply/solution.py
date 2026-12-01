import numpy as np
import pandas as pd


def dividend_funding(cash_flow, ticker):
    """Free cash flow against dividends and buy-backs, year by year, with a verdict."""
    flows = cash_flow[cash_flow["ticker"] == ticker].set_index("fiscal_year").sort_index()
    dividends = -flows["dividends_paid_m"] + 0.0                         # + 0.0 turns -0.0 into 0.0
    buy_backs = (-flows["shares_issued_repurchased_m"]).clip(lower=0)    # issues are not payouts
    fcf = flows["free_cash_flow_m"]
    table = pd.DataFrame(index=flows.index)
    table["free_cash_flow_m"] = fcf
    table["dividends_paid_m"] = dividends
    table["buy_backs_m"] = buy_backs
    table["fcf_dividend_cover"] = (fcf / dividends).where(dividends > 0)
    table["fcf_after_payouts_m"] = fcf - dividends - buy_backs
    table["net_borrowing_m"] = flows["net_borrowing_m"]
    table["verdict"] = np.select(
        [(dividends == 0) & (buy_backs == 0), table["fcf_after_payouts_m"] >= 0, fcf >= dividends],
        ["no payouts", "covered", "dividend covered, buy-backs not"],
        default="dividend not covered",
    )
    return table


income = pd.read_csv("income_statement.csv")
cash_flow = pd.read_csv("cash_flow.csv")
cinder = dividend_funding(cash_flow, "CDG")
print(cinder.round(2).to_string())

dps_2025 = income.loc[(income["ticker"] == "CDG") & (income["fiscal_year"] == 2025), "dividend_per_share"].iloc[0]
FINDINGS = {
    "dividend_yield": dps_2025 / 85.58,
    "fcf_cover_fy2025": float(cinder.loc[2025, "fcf_dividend_cover"]),
    "shortfall_years": int((cinder["fcf_after_payouts_m"] < 0).sum()),
    "dividend_covered_fy2025": bool(cinder.loc[2025, "free_cash_flow_m"] >= cinder.loc[2025, "dividends_paid_m"]),
    "note": (
        "Cinder Gas paid its FY2025 dividend from the cash its business generated, with about half as much "
        "again to spare. Its share buy-backs on top of the dividend were partly paid for with new borrowing in "
        "each of the last two years, and those would be the first thing to stop if cash grew tighter."
    ),
}
print(FINDINGS)
