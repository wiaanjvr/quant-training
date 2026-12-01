# Explore: returns on equity, taken apart. Nothing here is graded.
import pandas as pd

banks = pd.read_csv("two_banks.csv")
banks["net_margin"] = banks["net_income_m"] / banks["revenue_m"]
banks["asset_turnover"] = banks["revenue_m"] / banks["total_assets_m"]
banks["equity_multiplier"] = banks["total_assets_m"] / banks["total_equity_m"]
banks["roe"] = banks["net_income_m"] / banks["total_equity_m"]
print(banks[banks["fiscal_year"] == 2025][["name", "net_margin", "asset_turnover", "equity_multiplier", "roe"]].to_string())

income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
both = income.merge(balance, on=["ticker", "fiscal_year", "currency"])
both["equity_multiplier"] = both["total_assets_m"] / both["total_equity_m"]
both["roe"] = both["net_income_m"] / both["total_equity_m"]
tax_rate = (both["tax_expense_m"] / both["pre_tax_income_m"]).where(both["pre_tax_income_m"] > 0, 0.0)
nopat = both["operating_profit_m"] * (1 - tax_rate)
both["roic"] = nopat / (both["total_equity_m"] + both["short_term_debt_m"] + both["long_term_debt_m"] - both["cash_m"])

ticker = "TMH"
company = both[(both["ticker"] == ticker) & (both["fiscal_year"] == 2025)]
print()
print(company[["ticker", "equity_multiplier", "roe", "roic"]].round(4).to_string())
