# Explore: Tarn Steel (TRS), a GBP-listed steelmaker. Nothing here is graded.
import pandas as pd

income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")

trs_income = income[income["ticker"] == "TRS"].set_index("fiscal_year")
trs_balance = balance[balance["ticker"] == "TRS"].set_index("fiscal_year")

close = 8.83                                        # GBP, the close on 30 October 2026
shares = trs_balance.loc[2025, "shares_year_end_m"]  # millions, at the FY2025 year end
market_cap = close * shares                          # GBP millions

net_income = trs_income["net_income_m"]
print("Market cap (GBP m):", round(market_cap, 2))
print(net_income)

# Try: pe_by_year = market_cap / net_income
