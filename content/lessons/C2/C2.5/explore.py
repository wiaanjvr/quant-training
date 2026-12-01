# Explore: earnings per share and how the dividend was paid. Nothing here is graded.
import pandas as pd

income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
cash_flow = pd.read_csv("cash_flow.csv")

ticker = "CDG"
inc = income[income["ticker"] == ticker].set_index("fiscal_year")
bal = balance[balance["ticker"] == ticker].set_index("fiscal_year")
flows = cash_flow[cash_flow["ticker"] == ticker].set_index("fiscal_year")

per_share = pd.DataFrame({
    "eps_basic": inc["eps_basic"],
    "dps": inc["dividend_per_share"],
    "earnings_cover": inc["eps_basic"] / inc["dividend_per_share"],
})
funding = pd.DataFrame({
    "free_cash_flow": flows["free_cash_flow_m"],
    "dividends_paid": -flows["dividends_paid_m"],
    "buy_backs": (-flows["shares_issued_repurchased_m"]).clip(lower=0),
    "net_borrowing": flows["net_borrowing_m"],
})
funding["fcf_cover"] = funding["free_cash_flow"] / funding["dividends_paid"]
funding["after_payouts"] = funding["free_cash_flow"] - funding["dividends_paid"] - funding["buy_backs"]

print(ticker, "per share")
print(per_share.round(2).to_string())
print("\nHow the payouts were funded (millions)")
print(funding.round(2).to_string())
